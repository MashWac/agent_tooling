<?php

namespace App\Http\Controllers;

use App\Models\TaskTestCase;
use Illuminate\Http\Request;

class TaskTestCaseController extends Controller
{
    public function index($task_id)
    {
        $testCases = TaskTestCase::where('task_id', $task_id)->get();
        return response()->json($testCases);
    }

    public function store(Request $request, $task_id)
    {
        $validated = $request->validate([
            'description' => 'required|string',
            'expected_output' => 'required|string',
        ]);

        $validated['task_id'] = $task_id;
        $testCase = TaskTestCase::create($validated);
        return response()->json($testCase, 201);
    }

    public function update(Request $request, $id)
    {
        $testCase = TaskTestCase::findOrFail($id);

        $validated = $request->validate([
            'result' => 'required|in:pass,fail,pending',
            'failure_reason' => 'nullable|string',
        ]);

        $testCase->update($validated);
        return response()->json($testCase);
    }
}
