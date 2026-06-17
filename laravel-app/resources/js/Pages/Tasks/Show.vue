<script setup>
import { ref } from 'vue';
import AuthenticatedLayout from '@/Layouts/AuthenticatedLayout.vue';
import { Head, Link, router } from '@inertiajs/vue3';
import axios from 'axios';

const props = defineProps({
    task: {
        type: Object,
        required: true
    }
});
const resetLoading = ref(false);
const resumeLoading = ref(false);
const followupLoading = ref(false);
const followupText = ref('');

async function submitFollowup() {
    if (!followupText.value.trim()) return;
    followupLoading.value = true;
    try {
        const response = await axios.post(`/api/tasks/${props.task.id}/followup`, {
            description: followupText.value
        });
        window.location.href = `/tasks/${response.data.id}`;
    } catch (err) {
        alert('Failed to submit follow-up: ' + (err.response?.data?.message || err.message));
    } finally {
        followupLoading.value = false;
    }
}

async function resetTask() {
    if (!confirm('Are you sure you want to reset this task and rerun execution? This will reset retry counts, checkpoints, and re-trigger the coordinator.')) return;
    resetLoading.value = true;
    try {
        await axios.put(`/api/tasks/${props.task.id}`, {
            status: 'pending',
            retry_count: 0,
            sub_agent_id: null,
            checkpoint_index: 0,
            checkpoint_data: null
        });
        window.location.reload();
    } catch (err) {
        alert('Failed to reset task: ' + (err.response?.data?.message || err.message));
    } finally {
        resetLoading.value = false;
    }
}

async function resumeTask() {
    if (!confirm('Are you sure you want to resume this task from the last successful checkpoint?')) return;
    resumeLoading.value = true;
    try {
        await axios.put(`/api/tasks/${props.task.id}`, {
            status: 'pending',
            retry_count: 0
        });
        window.location.reload();
    } catch (err) {
        alert('Failed to resume task: ' + (err.response?.data?.message || err.message));
    } finally {
        resumeLoading.value = false;
    }
}

async function deleteTask() {
    if (!confirm('Are you sure you want to cancel/delete this task?')) return;
    try {
        await axios.delete(`/api/tasks/${props.task.id}`);
        router.visit(`/topics/${props.task.topic_id}`);
    } catch (err) {
        alert('Failed to delete task: ' + (err.response?.data?.message || err.message));
    }
}

function formatDate(dateStr) {
    return new Date(dateStr).toLocaleString(undefined, {
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit'
    });
}
</script>

<template>
    <Head :title="`Task: ${task.title}`" />

    <AuthenticatedLayout>
        <template #header>
            <div class="flex flex-col md:flex-row md:items-center justify-between gap-4">
                <div>
                    <div class="flex items-center gap-3">
                        <Link :href="`/topics/${task.topic_id}`" class="text-sm font-semibold text-indigo-600 hover:text-indigo-800 transition">
                            &larr; Back to {{ task.topic?.title || 'Topic' }}
                        </Link>
                        <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-bold uppercase" :class="
                            task.status === 'passed' ? 'bg-green-100 text-green-800' :
                            task.status === 'failed' ? 'bg-red-100 text-red-800' :
                            task.status === 'escalated' ? 'bg-rose-100 text-rose-800 ring-1 ring-rose-500/20' :
                            task.status === 'in_progress' ? 'bg-blue-100 text-blue-800 animate-pulse' :
                            'bg-gray-100 text-gray-800'
                        ">
                            {{ task.status }}
                        </span>
                    </div>
                    <h2 class="text-3xl font-extrabold leading-tight text-gray-900 mt-1 font-sans">
                        {{ task.title }}
                    </h2>
                </div>
                <div class="flex items-center gap-2">
                    <button
                        v-if="task.status === 'failed' || task.status === 'escalated' || task.status === 'in_progress'"
                        @click="resumeTask"
                        :disabled="resumeLoading"
                        class="inline-flex items-center px-4 py-2 bg-green-600 hover:bg-green-700 disabled:opacity-50 text-white rounded-lg text-sm font-semibold shadow-sm transition"
                    >
                        {{ resumeLoading ? 'Resuming...' : 'Proceed from Checkpoint' }}
                    </button>
                    <button
                        @click="resetTask"
                        :disabled="resetLoading"
                        class="inline-flex items-center px-4 py-2 bg-amber-500 hover:bg-amber-600 disabled:opacity-50 text-white rounded-lg text-sm font-semibold shadow-sm transition"
                    >
                        {{ resetLoading ? 'Resetting...' : 'Reset & Rerun Task' }}
                    </button>
                    <button
                        @click="deleteTask"
                        class="inline-flex items-center px-4 py-2 bg-red-600 hover:bg-red-700 text-white rounded-lg text-sm font-semibold shadow-sm transition"
                    >
                        Cancel / Delete Task
                    </button>
                </div>
            </div>
        </template>

        <div class="py-8">
            <div class="mx-auto max-w-7xl sm:px-6 lg:px-8 space-y-8">
                <!-- Task Info Banner -->
                <div class="bg-white shadow-sm border border-gray-100 rounded-xl p-6">
                    <div class="grid grid-cols-1 md:grid-cols-3 gap-6">
                        <div class="md:col-span-2 space-y-3">
                            <h3 class="text-xs font-bold text-gray-400 uppercase tracking-wider">Instructions / Description</h3>
                            <p class="text-sm text-gray-700 whitespace-pre-wrap leading-relaxed">{{ task.description }}</p>
                        </div>
                        <div class="space-y-4 border-t md:border-t-0 md:border-l border-gray-100 pt-4 md:pt-0 md:pl-6">
                            <div>
                                <span class="block text-xs font-bold text-gray-400 uppercase tracking-wider">Assigned Worker</span>
                                <span class="text-sm font-bold text-gray-900 mt-1 block">
                                    <Link v-if="task.sub_agent" :href="`/agents/sub/${task.sub_agent.id}`" class="text-indigo-600 hover:underline">
                                        {{ task.sub_agent.name }}
                                    </Link>
                                    <span v-else class="text-gray-400 italic">Unassigned</span>
                                </span>
                            </div>
                            <div>
                                <span class="block text-xs font-bold text-gray-400 uppercase tracking-wider">Retry Counter</span>
                                <span class="text-sm font-semibold text-gray-800 mt-1 block" :class="task.retry_count > 0 ? 'text-amber-600 font-bold' : ''">
                                    {{ task.retry_count }} out of 3 maximum retries
                                </span>
                            </div>
                            <div>
                                <span class="block text-xs font-bold text-gray-400 uppercase tracking-wider">Pipeline Node</span>
                                <Link :href="`/topics/${task.topic_id}`" class="text-xs text-indigo-600 hover:underline font-semibold block mt-1">
                                    {{ task.topic?.title }}
                                </Link>
                            </div>
                        </div>
                    </div>
                </div>

                <!-- Follow-up Section -->
                <div class="bg-white shadow-sm border border-indigo-100 rounded-xl p-6 relative overflow-hidden">
                    <div class="absolute top-0 right-0 p-4 opacity-10">
                        <svg xmlns="http://www.w3.org/2000/svg" class="h-24 w-24 text-indigo-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
                        </svg>
                    </div>
                    <div class="relative">
                        <div v-if="task.parent_task" class="mb-6 pb-6 border-b border-gray-100">
                            <h3 class="text-xs font-bold text-gray-400 uppercase tracking-wider mb-2">Original Parent Task</h3>
                            <Link :href="`/tasks/${task.parent_task.id}`" class="text-sm font-semibold text-indigo-600 hover:text-indigo-800 flex items-center gap-2">
                                <svg xmlns="http://www.w3.org/2000/svg" class="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 10h10a8 8 0 018 8v2M3 10l6 6m-6-6l6-6" /></svg>
                                {{ task.parent_task.title }}
                            </Link>
                        </div>

                        <div v-if="task.child_tasks && task.child_tasks.length > 0" class="mb-6 pb-6 border-b border-gray-100">
                            <h3 class="text-xs font-bold text-gray-400 uppercase tracking-wider mb-2">Follow-up Tasks</h3>
                            <ul class="space-y-2">
                                <li v-for="child in task.child_tasks" :key="child.id">
                                    <Link :href="`/tasks/${child.id}`" class="text-sm font-medium text-gray-700 hover:text-indigo-600 flex items-center gap-2">
                                        <span class="w-1.5 h-1.5 rounded-full bg-indigo-400"></span>
                                        {{ child.title }}
                                        <span class="text-xs text-gray-400 ml-2">({{ child.status }})</span>
                                    </Link>
                                </li>
                            </ul>
                        </div>

                        <h3 class="text-lg font-bold text-gray-900 mb-3">Ask a Follow-up Question</h3>
                        <p class="text-sm text-gray-500 mb-4">Need the agent to expand on this task or make adjustments? Submitting a follow-up will create a new linked task assigned directly to the same worker with full context of this conversation.</p>
                        
                        <div class="space-y-3">
                            <textarea 
                                v-model="followupText" 
                                rows="3" 
                                placeholder="E.g., Can you also include the data for 2026? or Please refactor the code you just wrote to use interfaces..." 
                                class="w-full rounded-lg border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 sm:text-sm resize-none"
                            ></textarea>
                            <div class="flex justify-end">
                                <button 
                                    @click="submitFollowup" 
                                    :disabled="followupLoading || !followupText.trim()"
                                    class="inline-flex items-center px-4 py-2 border border-transparent rounded-lg shadow-sm text-sm font-medium text-white bg-indigo-600 hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500 disabled:opacity-50 transition-colors"
                                >
                                    <svg v-if="followupLoading" class="animate-spin -ml-1 mr-2 h-4 w-4 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24"><circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle><path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path></svg>
                                    {{ followupLoading ? 'Dispatching...' : 'Dispatch Follow-up Task' }}
                                </button>
                            </div>
                        </div>
                    </div>
                </div>

                <!-- Test cases -->
                <div class="bg-white shadow-sm border border-gray-100 rounded-xl p-6">
                    <h3 class="text-lg font-bold text-gray-900 mb-4">Pipeline Test Coverage</h3>
                    <div v-if="task.test_cases && task.test_cases.length > 0" class="overflow-x-auto">
                        <table class="min-w-full divide-y divide-gray-200">
                            <thead>
                                <tr class="bg-gray-50">
                                    <th class="px-6 py-3 text-left text-xs font-bold text-gray-400 uppercase tracking-wider">Test Case</th>
                                    <th class="px-6 py-3 text-left text-xs font-bold text-gray-400 uppercase tracking-wider">Expected Output</th>
                                    <th class="px-6 py-3 text-left text-xs font-bold text-gray-400 uppercase tracking-wider">Result</th>
                                    <th class="px-6 py-3 text-left text-xs font-bold text-gray-400 uppercase tracking-wider">Diagnostics / Failure Reason</th>
                                </tr>
                            </thead>
                            <tbody class="bg-white divide-y divide-gray-100">
                                <tr v-for="tc in task.test_cases" :key="tc.id" class="hover:bg-gray-50/50 transition">
                                    <td class="px-6 py-4 text-sm font-bold text-gray-900">{{ tc.description }}</td>
                                    <td class="px-6 py-4 text-sm text-gray-600 font-mono">{{ tc.expected_output }}</td>
                                    <td class="px-6 py-4 whitespace-nowrap">
                                        <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-bold uppercase" :class="
                                            tc.result === 'pass' ? 'bg-green-100 text-green-800' :
                                            tc.result === 'fail' ? 'bg-red-100 text-red-800' :
                                            'bg-yellow-100 text-yellow-800'
                                        ">
                                            {{ tc.result }}
                                        </span>
                                    </td>
                                    <td class="px-6 py-4 text-xs text-red-600 font-semibold max-w-xs truncate">
                                        {{ tc.failure_reason || '—' }}
                                    </td>
                                </tr>
                            </tbody>
                        </table>
                    </div>
                    <div v-else class="text-center py-6 text-gray-500 text-sm">
                        No test cases are registered for this task.
                    </div>
                </div>

                <!-- Timeline / Logs -->
                <div class="bg-white shadow-sm border border-gray-100 rounded-xl p-6">
                    <h3 class="text-lg font-bold text-gray-900 mb-6">Task Execution Log Timeline</h3>
                    <div v-if="task.logs && task.logs.length > 0" class="flow-root">
                        <ul role="list" class="-mb-8">
                            <li v-for="(log, logIdx) in task.logs" :key="log.id">
                                <div class="relative pb-8">
                                    <span v-if="logIdx !== task.logs.length - 1" class="absolute left-6 top-6 -ml-px h-full w-0.5 bg-gray-150" aria-hidden="true"></span>
                                    <div class="relative flex space-x-4 items-start">
                                        <!-- Agent icon indicator -->
                                        <span class="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl shadow-sm border" :class="
                                            log.agent_type === 'parent-agent' ? 'bg-purple-50 border-purple-200 text-purple-700' :
                                            log.agent_type === 'topic-agents' ? 'bg-blue-50 border-blue-200 text-blue-700' :
                                            'bg-teal-50 border-teal-200 text-teal-700'
                                        ">
                                            <span class="text-xs font-bold uppercase tracking-tight">
                                                {{ 
                                                    log.agent_type === 'parent-agent' ? 'PAR' :
                                                    log.agent_type === 'topic-agents' ? 'TOP' : 'SUB'
                                                }}
                                            </span>
                                        </span>

                                        <div class="flex-1 min-w-0 bg-gray-50/50 p-4 border border-gray-100 rounded-xl">
                                            <div class="flex justify-between items-center mb-1">
                                                <span class="text-xs font-bold text-gray-900">
                                                    {{ 
                                                        log.agent_type === 'parent-agent' ? 'Parent Coordinator' :
                                                        log.agent_type === 'topic-agents' ? 'Topic Swarm Manager' : 'Specialist Worker'
                                                    }}
                                                </span>
                                                <span class="text-[10px] text-gray-400 font-semibold">{{ formatDate(log.created_at) }}</span>
                                            </div>
                                            <p class="text-sm text-gray-700 whitespace-pre-wrap leading-relaxed font-mono bg-white p-3 border border-gray-100 rounded-lg mt-2 text-xs">
                                                {{ log.message }}
                                            </p>
                                        </div>
                                    </div>
                                </div>
                            </li>
                        </ul>
                    </div>
                    <div v-else class="text-center py-8 text-gray-500 text-sm">
                        No runtime logs have been recorded for this task yet.
                    </div>
                </div>

            </div>
        </div>
    </AuthenticatedLayout>
</template>
