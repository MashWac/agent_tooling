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
        
        $this->ensureDirectoryPermissions($topic->directory_path);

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
        
        $this->ensureDirectoryPermissions($topic->directory_path);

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
                \Illuminate\Support\Facades\Log::info("Dispatching task {$task->id} (Retry: {$task->retry_count}) to Python topic agent: {$pythonApiUrl}/agent/topics/dispatch");
                $response = \Illuminate\Support\Facades\Http::post("{$pythonApiUrl}/agent/topics/dispatch", [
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
                \Illuminate\Support\Facades\Log::info("Received response for task {$task->id} from Python topic agent. Status: " . $response->status());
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
    public function chat(Request $request, $id)
    {
        $topic = Topic::findOrFail($id);
        $topicAgent = $topic->topicAgent;
        if (!$topicAgent) {
            return response()->json(['message' => 'Topic agent not configured.'], 400);
        }

        $validated = $request->validate([
            'message' => 'required|string',
            'history' => 'array',
        ]);

        $pythonApiUrl = env('PYTHON_AGENT_API', 'http://localhost:8001');

        try {
            \Illuminate\Support\Facades\Log::info("Dispatching chat request for topic {$topic->id} to Python agent: {$pythonApiUrl}/agent/topics/chat");
            $response = \Illuminate\Support\Facades\Http::post("{$pythonApiUrl}/agent/topics/chat", [
                'topic_agent_id' => $topicAgent->id,
                'topic_id' => $topic->id,
                'message' => $validated['message'],
                'history' => $validated['history'] ?? []
            ]);
            \Illuminate\Support\Facades\Log::info("Received chat response for topic {$topic->id}. Status: " . $response->status());

            return response()->json($response->json());
        } catch (\Exception $e) {
            \Illuminate\Support\Facades\Log::error("Could not communicate with Python Agent API: " . $e->getMessage());
            return response()->json(['message' => 'Could not communicate with Topic Agent'], 500);
        }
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
