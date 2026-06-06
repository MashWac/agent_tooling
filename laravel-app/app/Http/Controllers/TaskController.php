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
        ]);

        $topicAgent = TopicAgent::where('topic_id', $topic_id)->firstOrFail();

        $validated['topic_id'] = $topic_id;
        $validated['topic_agent_id'] = $topicAgent->id;
        $validated['status'] = $validated['status'] ?? 'pending';
        
        $task = Task::create($validated);

        if ($task->status === 'pending') {
            $this->dispatchToPython($task);
        }

        return response()->json($task, 201);
    }

    public function show($id)
    {
        $task = Task::with(['testCases', 'logs'])->findOrFail($id);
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
        ]);

        $task->update($validated);

        if ($task->status === 'pending') {
            $task->logs()->delete();
            $task->testCases()->update([
                'result' => 'pending',
                'failure_reason' => null
            ]);
            $this->dispatchToPython($task);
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

    private function dispatchToPython(Task $task)
    {
        try {
            $pythonApiUrl = env('PYTHON_AGENT_API', 'http://localhost:8001');
            \Illuminate\Support\Facades\Http::post("{$pythonApiUrl}/agent/topics/dispatch", [
                'topic_agent_id' => $task->topic_agent_id,
                'topic_id' => $task->topic_id,
                'task' => [
                    'id' => $task->id,
                    'title' => $task->title,
                    'description' => $task->description,
                    'status' => $task->status,
                    'retry_count' => $task->retry_count,
                ]
            ]);
        } catch (\Exception $e) {
            \Illuminate\Support\Facades\Log::warning("Could not dispatch task {$task->id} to python agents: " . $e->getMessage());
        }
    }
}
