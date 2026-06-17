<script setup>
import { ref } from 'vue';
import AuthenticatedLayout from '@/Layouts/AuthenticatedLayout.vue';
import { Head, Link, router } from '@inertiajs/vue3';
import axios from 'axios';

const props = defineProps({
    escalatedTasks: {
        type: Array,
        required: true
    }
});

const activeTaskIndex = ref(0);
const redefineText = ref('');
const loadingAction = ref(false);

async function handleRedefine(taskId) {
    if (!redefineText.value.trim()) return;
    loadingAction.value = true;
    try {
        await axios.put(`/api/tasks/${taskId}`, {
            description: redefineText.value,
            retry_count: 0,
            status: 'pending'
        });
        redefineText.value = '';
        alert('Task description updated and retry count reset to 0.');
        router.reload();
    } catch (err) {
        alert('Failed to redefine task: ' + (err.response?.data?.message || err.message));
    } finally {
        loadingAction.value = false;
    }
}

async function handleSkip(taskId) {
    if (!confirm('Are you sure you want to skip this task? It will be marked as passed.')) return;
    loadingAction.value = true;
    try {
        await axios.put(`/api/tasks/${taskId}`, {
            status: 'passed'
        });
        alert('Task has been marked as passed (skipped).');
        router.reload();
    } catch (err) {
        alert('Failed to skip task: ' + (err.response?.data?.message || err.message));
    } finally {
        loadingAction.value = false;
    }
}

async function handleResume(taskId) {
    loadingAction.value = true;
    try {
        await axios.put(`/api/tasks/${taskId}`, {
            status: 'pending',
            retry_count: 0
        });
        alert('Resuming task from the last successful checkpoint...');
        router.reload();
    } catch (err) {
        alert('Failed to resume task: ' + (err.response?.data?.message || err.message));
    } finally {
        loadingAction.value = false;
    }
}

async function handleAbort(topicId) {
    if (!confirm('Are you sure you want to abort this topic swarm? This will mark the topic as failed.')) return;
    loadingAction.value = true;
    try {
        await axios.put(`/api/topics/${topicId}`, {
            status: 'failed'
        });
        alert('Topic pipeline has been aborted and marked as failed.');
        router.reload();
    } catch (err) {
        alert('Failed to abort pipeline: ' + (err.response?.data?.message || err.message));
    } finally {
        loadingAction.value = false;
    }
}

function formatDate(dateStr) {
    return new Date(dateStr).toLocaleString(undefined, {
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
    });
}
</script>

<template>
    <Head title="Escalation Inbox" />

    <AuthenticatedLayout>
        <template #header>
            <h2 class="text-2xl font-bold leading-tight text-gray-800">
                Escalation Inbox
            </h2>
        </template>

        <div class="py-8">
            <div class="mx-auto max-w-7xl sm:px-6 lg:px-8">
                <div v-if="escalatedTasks.length > 0" class="grid grid-cols-1 lg:grid-cols-3 gap-8">
                    <!-- Left Sidebar - List of Escalated Tasks -->
                    <div class="lg:col-span-1 space-y-4">
                        <h3 class="text-sm font-bold text-gray-400 uppercase tracking-wider">Escalated Queue</h3>
                        <div class="space-y-3">
                            <button
                                v-for="(task, idx) in escalatedTasks"
                                :key="task.id"
                                @click="activeTaskIndex = idx"
                                class="w-full text-left p-4 rounded-xl border transition duration-200"
                                :class="activeTaskIndex === idx ? 'bg-indigo-600 border-indigo-600 text-white shadow-md' : 'bg-white border-gray-100 hover:border-gray-200 text-gray-700'"
                            >
                                <div class="font-bold text-sm truncate">{{ task.title }}</div>
                                <div class="text-xs mt-1 truncate" :class="activeTaskIndex === idx ? 'text-indigo-200' : 'text-gray-400'">
                                    Topic: {{ task.topic?.title }}
                                </div>
                                <div class="flex items-center justify-between mt-3 text-[10px]">
                                    <span class="font-semibold">Retries: {{ task.retry_count }}</span>
                                    <span>{{ formatDate(task.updated_at) }}</span>
                                </div>
                            </button>
                        </div>
                    </div>

                    <!-- Right pane - Detailed view and actions -->
                    <div class="lg:col-span-2 space-y-6">
                        <div class="bg-white shadow-xl border border-gray-100 rounded-xl p-8 space-y-6">
                            <!-- Task header -->
                            <div class="flex flex-col sm:flex-row sm:items-center justify-between border-b border-gray-100 pb-4 gap-3">
                                <div>
                                    <span class="text-xs bg-rose-100 text-rose-800 font-bold px-2.5 py-0.5 rounded-full uppercase">
                                        Escalated
                                    </span>
                                    <h3 class="text-xl font-bold text-gray-900 mt-2">
                                        {{ escalatedTasks[activeTaskIndex].title }}
                                    </h3>
                                    <p class="text-xs text-gray-400 mt-1 font-semibold">
                                        Pipeline: <Link :href="`/topics/${escalatedTasks[activeTaskIndex].topic_id}`" class="text-indigo-600 hover:underline">{{ escalatedTasks[activeTaskIndex].topic?.title }}</Link>
                                    </p>
                                </div>
                                <div class="flex items-center gap-2">
                                    <button
                                        @click="handleResume(escalatedTasks[activeTaskIndex].id)"
                                        :disabled="loadingAction"
                                        class="px-4 py-2 border border-green-300 bg-green-50 hover:bg-green-100 text-green-700 text-xs font-semibold rounded-lg shadow-sm transition disabled:opacity-50"
                                    >
                                        Proceed (Resume)
                                    </button>
                                    <button
                                        @click="handleSkip(escalatedTasks[activeTaskIndex].id)"
                                        :disabled="loadingAction"
                                        class="px-4 py-2 border border-amber-300 bg-amber-50 hover:bg-amber-100 text-amber-700 text-xs font-semibold rounded-lg shadow-sm transition disabled:opacity-50"
                                    >
                                        Skip Task
                                    </button>
                                    <button
                                        @click="handleAbort(escalatedTasks[activeTaskIndex].topic_id)"
                                        :disabled="loadingAction"
                                        class="px-4 py-2 border border-red-300 bg-red-50 hover:bg-red-100 text-red-700 text-xs font-semibold rounded-lg shadow-sm transition disabled:opacity-50"
                                    >
                                        Abort Pipeline
                                    </button>
                                </div>
                            </div>

                            <!-- Description -->
                            <div>
                                <h4 class="text-xs font-bold text-gray-400 uppercase tracking-wider mb-2">Instructions Given</h4>
                                <p class="text-sm text-gray-700 bg-gray-50 border border-gray-100 rounded-lg p-4 leading-relaxed whitespace-pre-wrap font-sans">
                                    {{ escalatedTasks[activeTaskIndex].description }}
                                </p>
                            </div>

                            <!-- Unit test failures -->
                            <div>
                                <h4 class="text-xs font-bold text-gray-400 uppercase tracking-wider mb-3">Unit Test Failures</h4>
                                <div class="space-y-3">
                                    <div
                                        v-for="tc in escalatedTasks[activeTaskIndex].test_cases"
                                        :key="tc.id"
                                        class="p-4 rounded-xl border border-red-100"
                                        :class="tc.result === 'fail' ? 'bg-red-50/50' : 'bg-gray-50/50'"
                                    >
                                        <div class="flex items-center justify-between">
                                            <span class="text-sm font-bold text-gray-800">{{ tc.description }}</span>
                                            <span class="text-[10px] font-bold uppercase tracking-wider px-2 py-0.5 rounded" :class="
                                                tc.result === 'fail' ? 'bg-red-100 text-red-800' : 'bg-gray-200 text-gray-600'
                                            ">
                                                {{ tc.result }}
                                            </span>
                                        </div>
                                        <div class="text-xs text-gray-500 font-semibold mt-1">Expected: {{ tc.expected_output }}</div>
                                        <div v-if="tc.failure_reason" class="text-xs text-red-600 font-mono mt-2 pt-2 border-t border-red-100/50">
                                            Diagnosis: {{ tc.failure_reason }}
                                        </div>
                                    </div>
                                </div>
                            </div>

                            <!-- Redefine Form -->
                            <div class="border-t border-gray-100 pt-6">
                                <h4 class="text-xs font-bold text-gray-400 uppercase tracking-wider mb-3">Redefine Instruction</h4>
                                <form @submit.prevent="handleRedefine(escalatedTasks[activeTaskIndex].id)" class="space-y-3">
                                    <textarea
                                        v-model="redefineText"
                                        rows="4"
                                        placeholder="Clarify the task objectives, correct assumptions, or give the coordinator new parameters..."
                                        class="block w-full rounded-lg border-gray-300 shadow-sm text-sm focus:border-indigo-500 focus:ring-indigo-500"
                                        required
                                    ></textarea>
                                    <div class="flex justify-end">
                                        <button
                                            type="submit"
                                            :disabled="loadingAction || !redefineText.trim()"
                                            class="inline-flex items-center px-4 py-2 bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-semibold rounded-lg shadow-sm transition disabled:opacity-50"
                                        >
                                            Reset Retries & Resume Swarm
                                        </button>
                                    </div>
                                </form>
                            </div>
                        </div>
                    </div>
                </div>
                <div v-else class="text-center py-16 bg-white border border-gray-150 rounded-xl shadow-sm text-gray-500">
                    <svg class="mx-auto h-12 w-12 text-gray-300" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                    </svg>
                    <h3 class="mt-2 text-sm font-bold text-gray-900">Queue is Clear</h3>
                    <p class="mt-1 text-xs text-gray-400 font-semibold">No swarm tasks are currently escalated to your inbox.</p>
                </div>
            </div>
        </div>
    </AuthenticatedLayout>
</template>
