<?php

namespace App\Http\Controllers;

use App\Models\TaskLog;
use Illuminate\Http\Request;

class TaskLogController extends Controller
{
    public function index($task_id)
    {
        $logs = TaskLog::where('task_id', $task_id)->orderBy('created_at', 'asc')->get();
        return response()->json($logs);
    }

    public function store(Request $request, $task_id)
    {
        $validated = $request->validate([
            'agent_type' => 'required|string',
            'agent_id' => 'required|string',
            'message' => 'required|string',
        ]);

        $validated['task_id'] = $task_id;
        $log = TaskLog::create($validated);
        return response()->json($log, 201);
    }
}
