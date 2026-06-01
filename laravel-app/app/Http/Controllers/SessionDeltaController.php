<?php

namespace App\Http\Controllers;

use App\Models\SessionDelta;
use App\Models\TopicAgent;
use Illuminate\Http\Request;

class SessionDeltaController extends Controller
{
    public function index($topic_id)
    {
        $topicAgent = TopicAgent::where('topic_id', $topic_id)->firstOrFail();
        
        // Returns last 10 session deltas
        $deltas = SessionDelta::where('topic_agent_id', $topicAgent->id)
                    ->orderBy('session_number', 'desc')
                    ->take(10)
                    ->get();
                    
        return response()->json($deltas);
    }

    public function store(Request $request, $topic_id)
    {
        $topicAgent = TopicAgent::where('topic_id', $topic_id)->firstOrFail();

        $validated = $request->validate([
            'session_number' => 'required|integer',
            'changes_summary' => 'required|string',
        ]);

        $validated['topic_agent_id'] = $topicAgent->id;
        $delta = SessionDelta::create($validated);

        // Optional: Ensure only 10 latest remain, delete older ones (or let it grow, requirements say "retain last 10", so returning top 10 might be enough).
        
        return response()->json($delta, 201);
    }
}
