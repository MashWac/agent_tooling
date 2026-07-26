<?php

namespace App\Http\Controllers;

use App\Models\SubAgent;
use App\Models\TopicAgent;
use Illuminate\Http\Request;

class SubAgentController extends Controller
{
    public function index($topic_id)
    {
        $topicAgent = TopicAgent::where('topic_id', $topic_id)->firstOrFail();
        return response()->json($topicAgent->subAgents);
    }

    public function store(Request $request, $topic_id)
    {
        $topicAgent = TopicAgent::where('topic_id', $topic_id)->firstOrFail();

        $validated = $request->validate([
            'name' => 'required|string|max:255',
            'model' => 'required|string',
            'provider' => 'required|string',
            'soul' => 'nullable|string',
            'identity' => 'nullable|string',
            'personality' => 'nullable|string',
            'skills' => 'nullable|array',
            'tools' => 'nullable|array',
        ]);

        $validated['topic_agent_id'] = $topicAgent->id;
        $subAgent = SubAgent::create($validated);
        
        // Ensure directory has correct permissions when a sub-agent is added
        $topic = \App\Models\Topic::find($topic_id);
        if ($topic) {
            $this->ensureDirectoryPermissions($topic->directory_path);
        }

        return response()->json($subAgent, 201);
    }

    public function show($id)
    {
        $subAgent = SubAgent::findOrFail($id);
        return response()->json($subAgent);
    }

    public function update(Request $request, $id)
    {
        $subAgent = SubAgent::findOrFail($id);

        $validated = $request->validate([
            'name' => 'sometimes|required|string|max:255',
            'model' => 'sometimes|required|string',
            'provider' => 'sometimes|required|string',
            'soul' => 'nullable|string',
            'identity' => 'nullable|string',
            'personality' => 'nullable|string',
            'skills' => 'nullable|array',
            'tools' => 'nullable|array',
        ]);

        $subAgent->update($validated);
        return response()->json($subAgent);
    }

    public function destroy($id)
    {
        $subAgent = SubAgent::findOrFail($id);
        $subAgent->delete();
        return response()->json(['message' => 'Sub-agent deleted successfully']);
    }
}
