<?php

use Illuminate\Http\Request;
use Illuminate\Support\Facades\Route;
use App\Http\Controllers\ParentAgentController;
use App\Http\Controllers\TopicController;
use App\Http\Controllers\TopicAgentController;
use App\Http\Controllers\SubAgentController;
use App\Http\Controllers\TaskController;
use App\Http\Controllers\TaskTestCaseController;
use App\Http\Controllers\TaskLogController;
use App\Http\Controllers\SessionDeltaController;

// Parent Agent
Route::prefix('parent-agent')->group(function () {
    Route::get('/', [ParentAgentController::class, 'show']);
    Route::put('/', [ParentAgentController::class, 'update']);
    
    Route::get('/topic-summaries', [ParentAgentController::class, 'topicSummaries']);
    Route::put('/topic-summaries/{topic_id}', [ParentAgentController::class, 'updateTopicSummary']);
});

Route::prefix('parent-agents')->group(function () {
    Route::get('/{id}', [ParentAgentController::class, 'show']);
    Route::put('/{id}', [ParentAgentController::class, 'update']);
});

// Topics
Route::post('topics/{id}/run', [TopicController::class, 'run']);
Route::post('topics/{id}/chat', [TopicController::class, 'chat']);
Route::apiResource('topics', TopicController::class);

// Topic Agents
Route::prefix('topics/{topic_id}/agent')->group(function () {
    Route::post('/', [TopicAgentController::class, 'store']);
    Route::get('/', [TopicAgentController::class, 'show']);
    Route::put('/', [TopicAgentController::class, 'update']);
    Route::put('/summary', [TopicAgentController::class, 'updateSummary']);
    
    // Session Deltas
    Route::get('/session-deltas', [SessionDeltaController::class, 'index']);
    Route::post('/session-deltas', [SessionDeltaController::class, 'store']);
});

Route::prefix('topic-agents')->group(function () {
    Route::get('/{id}', [TopicAgentController::class, 'showById']);
    Route::put('/{id}', [TopicAgentController::class, 'updateById']);
});

// Sub-Agents
Route::prefix('topics/{topic_id}/sub-agents')->group(function () {
    Route::get('/', [SubAgentController::class, 'index']);
    Route::post('/', [SubAgentController::class, 'store']);
});
Route::prefix('sub-agents')->group(function () {
    Route::get('/{id}', [SubAgentController::class, 'show']);
    Route::put('/{id}', [SubAgentController::class, 'update']);
    Route::delete('/{id}', [SubAgentController::class, 'destroy']);
});

// Tasks
Route::prefix('topics/{topic_id}/tasks')->group(function () {
    Route::get('/', [TaskController::class, 'index']);
    Route::post('/', [TaskController::class, 'store']);
});
Route::prefix('tasks')->group(function () {
    Route::get('/{id}', [TaskController::class, 'show']);
    Route::put('/{id}', [TaskController::class, 'update']);
    Route::delete('/{id}', [TaskController::class, 'destroy']);
    Route::post('/{id}/escalate', [TaskController::class, 'escalate']);
    Route::post('/{id}/followup', [TaskController::class, 'followup']);
    
    // Test Cases
    Route::get('/{task_id}/test-cases', [TaskTestCaseController::class, 'index']);
    Route::post('/{task_id}/test-cases', [TaskTestCaseController::class, 'store']);
    
    // Logs
    Route::get('/{task_id}/logs', [TaskLogController::class, 'index']);
    Route::post('/{task_id}/logs', [TaskLogController::class, 'store']);
});

// Standalone Test Case update
Route::put('/test-cases/{id}', [TaskTestCaseController::class, 'update']);

Route::get('/available-tools', function() {
    return response()->json(App\Models\AvailableTool::all());
});

Route::post('/available-tools', function(Illuminate\Http\Request $request) {
    $validated = $request->validate([
        'name' => 'required|string|unique:available_tools,name'
    ]);
    $tool = App\Models\AvailableTool::create($validated);
    return response()->json($tool, 201);
});
