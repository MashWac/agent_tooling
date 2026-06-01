<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Concerns\HasUuids;
use Illuminate\Database\Eloquent\Factories\HasFactory;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;

class TaskLog extends Model
{
    use HasFactory, HasUuids;

    protected $fillable = [
        'task_id',
        'agent_type',
        'agent_id',
        'message',
    ];

    public function task(): BelongsTo
    {
        return $this->belongsTo(Task::class);
    }
}
