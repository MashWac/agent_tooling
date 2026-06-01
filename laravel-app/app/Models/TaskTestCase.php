<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Concerns\HasUuids;
use Illuminate\Database\Eloquent\Factories\HasFactory;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;

class TaskTestCase extends Model
{
    use HasFactory, HasUuids;

    protected $fillable = [
        'task_id',
        'description',
        'expected_output',
        'result',
        'failure_reason',
    ];

    public function task(): BelongsTo
    {
        return $this->belongsTo(Task::class);
    }
}
