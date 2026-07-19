<?php

namespace App\Http\Controllers;

use App\Models\Task;
use App\Models\TopicAgent;
use Illuminate\Http\Request;

class TaskController extends Controller
{
    public function index($topic_id)
    {
        $tasks = Task::where('topic_id', $topic_id)->get();
        return response()->json($tasks);
    }

    public function store(Request $request, $topic_id)
    {
        $validated = $request->validate([
            'title' => 'required|string|max:255',
            'description' => 'required|string',
            'status' => 'sometimes|required|in:pending,in_progress,passed,failed,escalated',
            'recurrence_interval' => 'sometimes|in:none,daily,weekly,monthly',
            'notify_only' => 'sometimes|boolean',
        ]);

        $topicAgent = TopicAgent::where('topic_id', $topic_id)->firstOrFail();

        $validated['topic_id'] = $topic_id;
        $validated['topic_agent_id'] = $topicAgent->id;
        $validated['status'] = $validated['status'] ?? 'pending';
        $validated['scheduled_at'] = now();
        $validated['recurrence_interval'] = $validated['recurrence_interval'] ?? 'none';
        $validated['notify_only'] = $validated['notify_only'] ?? false;
        
        $task = Task::create($validated);

        if ($task->status === 'pending') {
            if ($task->notify_only) {
                $task->update(['status' => 'escalated']);
            } else {
                $this->dispatchToPython($task);
            }
        }

        return response()->json($task, 201);
    }

    public function show($id)
    {
        $task = Task::with(['testCases', 'logs', 'parentTask', 'childTasks'])->findOrFail($id);
        return response()->json($task);
    }

    public function update(Request $request, $id)
    {
        $task = Task::findOrFail($id);

        $validated = $request->validate([
            'title' => 'sometimes|required|string|max:255',
            'description' => 'sometimes|required|string',
            'status' => 'sometimes|required|in:pending,in_progress,passed,failed,escalated',
            'retry_count' => 'sometimes|required|integer|min:0',
            'sub_agent_id' => 'nullable|exists:sub_agents,id',
            'checkpoint_index' => 'sometimes|required|integer|min:0',
            'checkpoint_data' => 'nullable|string',
            'recurrence_interval' => 'sometimes|in:none,daily,weekly,monthly',
            'notify_only' => 'sometimes|boolean',
        ]);

        $oldStatus = $task->status;
        $task->update($validated);

        $isReset = $request->has('retry_count') && $request->input('retry_count') === 0 && 
                   $request->has('checkpoint_index') && $request->input('checkpoint_index') === 0;

        if (($task->status === 'pending' && $oldStatus !== 'pending') || ($task->status === 'pending' && $isReset)) {
            $task->logs()->delete();
            $task->testCases()->update([
                'result' => 'pending',
                'failure_reason' => null
            ]);
            if ($task->notify_only) {
                $task->update(['status' => 'escalated']);
            } else {
                $this->dispatchToPython($task);
            }
        }

        if ($task->recurrence_interval !== 'none' && $task->status === 'passed' && $oldStatus !== 'passed') {
            $nextRun = match ($task->recurrence_interval) {
                'daily' => now()->addDay(),
                'weekly' => now()->addWeek(),
                'monthly' => now()->addMonth(),
                default => now(),
            };

            Task::create([
                'title' => $task->title,
                'description' => $task->description,
                'topic_id' => $task->topic_id,
                'topic_agent_id' => $task->topic_agent_id,
                'sub_agent_id' => $task->sub_agent_id,
                'parent_task_id' => $task->parent_task_id,
                'recurrence_interval' => $task->recurrence_interval,
                'notify_only' => $task->notify_only,
                'scheduled_at' => $nextRun,
                'status' => 'pending'
            ]);
        }

        return response()->json($task);
    }

    public function escalate(Request $request, $id)
    {
        $task = Task::findOrFail($id);
        $task->update(['status' => 'escalated']);

        $reason = $request->input('reason', 'Unknown reason');

        // Note: In a real implementation we might trigger a Notification or Event here
        // to alert the user about the escalation.

        return response()->json([
            'message' => 'Task escalated successfully',
            'task' => $task
        ]);
    }

    public function destroy($id)
    {
        $task = Task::findOrFail($id);
        $task->delete();
        return response()->json(['message' => 'Task deleted successfully']);
    }

    public function followup(Request $request, $id)
    {
        $parentTask = Task::findOrFail($id);

        $validated = $request->validate([
            'description' => 'required|string',
        ]);

        $task = Task::create([
            'title' => 'Follow-up: ' . $parentTask->title,
            'description' => $validated['description'],
            'topic_id' => $parentTask->topic_id,
            'topic_agent_id' => $parentTask->topic_agent_id,
            'sub_agent_id' => $parentTask->sub_agent_id,
            'parent_task_id' => $parentTask->id,
            'status' => 'pending'
        ]);

        if ($task->sub_agent_id) {
            $this->dispatchToPythonSubAgent($task);
        } else {
            $this->dispatchToPython($task);
        }

        return response()->json($task, 201);
    }

    private function dispatchToPythonSubAgent(Task $task)
    {
        try {
            $pythonApiUrl = env('PYTHON_AGENT_API', 'http://localhost:8001');
            \Illuminate\Support\Facades\Log::info("Dispatching task {$task->id} (Retry: {$task->retry_count}) to Python sub agent: {$pythonApiUrl}/agent/tasks/dispatch");
            $response = \Illuminate\Support\Facades\Http::post("{$pythonApiUrl}/agent/tasks/dispatch", [
                'sub_agent_id' => $task->sub_agent_id,
                'task' => [
                    'id' => $task->id,
                    'title' => $task->title,
                    'description' => $task->description,
                    'status' => $task->status,
                    'retry_count' => $task->retry_count,
                    'parent_task_id' => $task->parent_task_id,
                    'checkpoint_index' => $task->checkpoint_index,
                    'checkpoint_data' => $task->checkpoint_data,
                ]
            ]);
            \Illuminate\Support\Facades\Log::info("Received response for task {$task->id} from Python sub agent. Status: " . $response->status());
        } catch (\Exception $e) {
            \Illuminate\Support\Facades\Log::warning("Could not dispatch task {$task->id} to sub agent: " . $e->getMessage());
        }
    }

    private function dispatchToPython(Task $task)
    {
        try {
            $pythonApiUrl = env('PYTHON_AGENT_API', 'http://localhost:8001');
            \Illuminate\Support\Facades\Log::info("Dispatching task {$task->id} (Retry: {$task->retry_count}) to Python topic agent: {$pythonApiUrl}/agent/topics/dispatch");
            $response = \Illuminate\Support\Facades\Http::post("{$pythonApiUrl}/agent/topics/dispatch", [
                'topic_agent_id' => $task->topic_agent_id,
                'topic_id' => $task->topic_id,
                'task' => [
                    'id' => $task->id,
                    'title' => $task->title,
                    'description' => $task->description,
                    'status' => $task->status,
                    'retry_count' => $task->retry_count,
                    'parent_task_id' => $task->parent_task_id,
                    'checkpoint_index' => $task->checkpoint_index,
                    'checkpoint_data' => $task->checkpoint_data,
                ]
            ]);
            \Illuminate\Support\Facades\Log::info("Received response for task {$task->id} from Python topic agent. Status: " . $response->status());
        } catch (\Exception $e) {
            \Illuminate\Support\Facades\Log::warning("Could not dispatch task {$task->id} to python agents: " . $e->getMessage());
        }
    }
}
