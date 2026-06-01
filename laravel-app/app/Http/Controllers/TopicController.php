<?php

namespace App\Http\Controllers;

use App\Models\Topic;
use Illuminate\Http\Request;

class TopicController extends Controller
{
    public function index()
    {
        return response()->json(Topic::all());
    }

    public function store(Request $request)
    {
        $validated = $request->validate([
            'title' => 'required|string|max:255',
            'description' => 'nullable|string',
            'directory_path' => 'nullable|string',
        ]);

        $topic = Topic::create($validated);
        return response()->json($topic, 201);
    }

    public function show($id)
    {
        $topic = Topic::findOrFail($id);
        return response()->json($topic);
    }

    public function update(Request $request, $id)
    {
        $topic = Topic::findOrFail($id);

        $validated = $request->validate([
            'title' => 'sometimes|required|string|max:255',
            'description' => 'nullable|string',
            'directory_path' => 'nullable|string',
            'status' => 'sometimes|required|string',
        ]);

        $topic->update($validated);
        return response()->json($topic);
    }

    public function run($id)
    {
        $topic = Topic::findOrFail($id);
        $topicAgent = $topic->topicAgent;
        if (!$topicAgent) {
            return response()->json(['message' => 'Topic agent not configured.'], 400);
        }

        $pendingTasks = $topic->tasks()->where('status', 'pending')->get();
        if ($pendingTasks->isEmpty()) {
            return response()->json(['message' => 'No pending tasks to execute for this topic.'], 200);
        }

        $pythonApiUrl = env('PYTHON_AGENT_API', 'http://localhost:8001');

        $dispatchedCount = 0;
        foreach ($pendingTasks as $task) {
            try {
                \Illuminate\Support\Facades\Http::post("{$pythonApiUrl}/agent/topics/dispatch", [
                    'topic_agent_id' => $topicAgent->id,
                    'topic_id' => $topic->id,
                    'task' => [
                        'id' => $task->id,
                        'title' => $task->title,
                        'description' => $task->description,
                        'status' => $task->status,
                        'retry_count' => $task->retry_count,
                    ]
                ]);
                $dispatchedCount++;
            } catch (\Exception $e) {
                \Illuminate\Support\Facades\Log::warning("Could not dispatch task {$task->id} during swarm execution: " . $e->getMessage());
            }
        }

        return response()->json([
            'message' => "Successfully queued {$dispatchedCount} task(s) for execution.",
            'dispatched_count' => $dispatchedCount
        ]);
    }

    public function destroy($id)
    {
        $topic = Topic::findOrFail($id);
        $topic->delete();
        return response()->json([
            'message' => 'Topic and all associated agents, tasks, and summaries deleted successfully.'
        ]);
    }
}
