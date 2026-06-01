<?php

namespace App\Http\Controllers;

use App\Models\ParentAgent;
use App\Models\ParentTopicSummary;
use App\Models\Topic;
use Illuminate\Http\Request;

class ParentAgentController extends Controller
{
    public function show()
    {
        $agent = ParentAgent::first();
        if (!$agent) {
            return response()->json(['message' => 'Parent agent not configured'], 404);
        }
        return response()->json($agent);
    }

    public function update(Request $request)
    {
        $validated = $request->validate([
            'model' => 'required|string',
            'provider' => 'required|string',
            'soul' => 'nullable|string',
            'identity' => 'nullable|string',
            'personality' => 'nullable|string',
        ]);

        $agent = ParentAgent::first() ?? new ParentAgent();
        $agent->fill($validated);
        $agent->save();

        return response()->json($agent);
    }

    public function topicSummaries()
    {
        $summaries = ParentTopicSummary::with('topic')->get();
        return response()->json($summaries);
    }

    public function updateTopicSummary(Request $request, $topic_id)
    {
        $validated = $request->validate([
            'quick_summary' => 'required|string',
        ]);

        $agent = ParentAgent::first();
        if (!$agent) {
            return response()->json(['message' => 'Parent agent not configured'], 400);
        }

        $summary = ParentTopicSummary::firstOrCreate(
            ['parent_agent_id' => $agent->id, 'topic_id' => $topic_id]
        );
        
        $summary->quick_summary = $validated['quick_summary'];
        $summary->last_synced_at = now();
        $summary->save();

        return response()->json($summary);
    }
}
