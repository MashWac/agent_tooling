<?php

use App\Http\Controllers\ProfileController;
use App\Http\Controllers\WebDashboardController;
use Illuminate\Foundation\Application;
use Illuminate\Support\Facades\Route;
use Inertia\Inertia;

Route::get('/', function () {
    return redirect()->route('dashboard');
});

Route::middleware(['auth', 'verified'])->group(function () {
    Route::get('/dashboard', [WebDashboardController::class, 'index'])->name('dashboard');
    Route::get('/topics/create', [WebDashboardController::class, 'topicCreate'])->name('topics.create');
    Route::get('/topics/{id}', [WebDashboardController::class, 'topicShow'])->name('topics.show');
    Route::get('/agents/{type}/{id}', [WebDashboardController::class, 'agentProfile'])->name('agents.profile');
    Route::get('/tasks/{id}', [WebDashboardController::class, 'taskShow'])->name('tasks.show');
    Route::get('/escalations', [WebDashboardController::class, 'escalations'])->name('escalations.index');
    Route::get('/settings', [WebDashboardController::class, 'settings'])->name('settings.edit');
    Route::post('/settings', [WebDashboardController::class, 'updateSettings'])->name('settings.update');
});

Route::middleware('auth')->group(function () {
    Route::get('/profile', [ProfileController::class, 'edit'])->name('profile.edit');
    Route::patch('/profile', [ProfileController::class, 'update'])->name('profile.update');
    Route::delete('/profile', [ProfileController::class, 'destroy'])->name('profile.destroy');
});
 
require __DIR__.'/auth.php';

