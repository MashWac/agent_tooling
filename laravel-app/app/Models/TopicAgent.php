<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Concerns\HasUuids;
use Illuminate\Database\Eloquent\Factories\HasFactory;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;
use Illuminate\Database\Eloquent\Relations\HasMany;

class TopicAgent extends Model
{
    use HasFactory, HasUuids;

    protected $fillable = [
        'topic_id',
        'model',
        'provider',
        'soul',
        'identity',
        'personality',
        'detailed_summary',
    ];

    public function topic(): BelongsTo
    {
        return $this->belongsTo(Topic::class);
    }

    public function subAgents(): HasMany
    {
        return $this->hasMany(SubAgent::class);
    }

    public function sessionDeltas(): HasMany
    {
        return $this->hasMany(SessionDelta::class);
    }
}
