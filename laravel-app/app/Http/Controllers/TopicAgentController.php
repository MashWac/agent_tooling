<?php

namespace App\Http\Controllers;

use App\Models\TopicAgent;
use Illuminate\Http\Request;

class TopicAgentController extends Controller
{
    public function show($topic_id)
    {
        $agent = TopicAgent::where('topic_id', $topic_id)->first();
        if (!$agent) {
            return response()->json(['message' => 'Topic agent not found'], 404);
        }
        return response()->json($agent);
    }

    public function store(Request $request, $topic_id)
    {
        $validated = $request->validate([
            'model' => 'required|string',
            'provider' => 'required|string',
            'soul' => 'nullable|string',
            'identity' => 'nullable|string',
            'personality' => 'nullable|string',
        ]);

        $validated['topic_id'] = $topic_id;
        $agent = TopicAgent::create($validated);
        
        // Ensure directory has correct permissions when an agent is added
        $topic = \App\Models\Topic::find($topic_id);
        if ($topic) {
            $this->ensureDirectoryPermissions($topic->directory_path);
        }

        return response()->json($agent, 201);
    }

    public function update(Request $request, $topic_id)
    {
        $agent = TopicAgent::where('topic_id', $topic_id)->firstOrFail();

        $validated = $request->validate([
            'model' => 'sometimes|required|string',
            'provider' => 'sometimes|required|string',
            'soul' => 'nullable|string',
            'identity' => 'nullable|string',
            'personality' => 'nullable|string',
            'directory_summary' => 'nullable|string',
            'directory_summary_updated_at' => 'nullable|date',
        ]);

        $agent->update($validated);
        return response()->json($agent);
    }

    public function updateSummary(Request $request, $topic_id)
    {
        $agent = TopicAgent::where('topic_id', $topic_id)->firstOrFail();

        $validated = $request->validate([
            'detailed_summary' => 'required|string|max:5000',
        ]);

        $agent->update(['detailed_summary' => $validated['detailed_summary']]);
        return response()->json($agent);
    }

    public function showById($id)
    {
        $agent = TopicAgent::findOrFail($id);
        return response()->json($agent);
    }

    public function updateById(Request $request, $id)
    {
        $agent = TopicAgent::findOrFail($id);
        $validated = $request->validate([
            'model' => 'sometimes|required|string',
            'provider' => 'sometimes|required|string',
            'soul' => 'nullable|string',
            'identity' => 'nullable|string',
            'personality' => 'nullable|string',
            'directory_summary' => 'nullable|string',
            'directory_summary_updated_at' => 'nullable|date',
        ]);
        $agent->update($validated);
        return response()->json($agent);
    }
}
