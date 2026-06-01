<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Concerns\HasUuids;
use Illuminate\Database\Eloquent\Factories\HasFactory;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\HasOne;
use Illuminate\Database\Eloquent\Relations\HasMany;

class Topic extends Model
{
    use HasFactory, HasUuids;

    protected $fillable = [
        'title',
        'description',
        'directory_path',
        'status',
    ];

    public function topicAgent(): HasOne
    {
        return $this->hasOne(TopicAgent::class);
    }

    public function tasks(): HasMany
    {
        return $this->hasMany(Task::class);
    }
}
