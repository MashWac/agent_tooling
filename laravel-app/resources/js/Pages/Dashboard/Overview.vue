<script setup>
import { ref } from 'vue';
import AuthenticatedLayout from '@/Layouts/AuthenticatedLayout.vue';
import { Head, Link } from '@inertiajs/vue3';
import axios from 'axios';

const props = defineProps({
    topics: {
        type: Array,
        required: true
    },
    recentTasks: {
        type: Array,
        required: true
    },
    parentAgent: {
        type: [Object, null],
        required: true
    }
});

// Parent Agent edit/configure state
const parentConfigured = ref(!!props.parentAgent);
const editingParent = ref(false);
const parentForm = ref({
    provider: props.parentAgent?.provider || 'openai',
    model: props.parentAgent?.model || 'gpt-4o-mini',
    soul: props.parentAgent?.soul || 'You are the Parent Management Agent. Your job is to accept high-level user tasks, understand the overall state of the topics, and route tasks to the appropriate topic coordinators.',
    identity: props.parentAgent?.identity || 'Parent Agent',
    personality: props.parentAgent?.personality || 'Professional, overarching planner, coordinates multiple agent swarms.'
});

const providers = [
    { value: 'openai', name: 'OpenAI (Cloud)' },
    { value: 'claude', name: 'Anthropic Claude (Cloud)' },
    { value: 'nvidia', name: 'NVIDIA NIM (Cloud)' },
    { value: 'ollama', name: 'Ollama (Local)' },
    { value: 'gemini', name: 'Google Gemini (Cloud)' }
];

async function saveParentAgent() {
    try {
        const res = await axios.put('/api/parent-agent', parentForm.value);
        parentConfigured.value = true;
        editingParent.value = false;
        // Refresh page data
        window.location.reload();
    } catch (err) {
        alert('Failed to configure parent agent: ' + (err.response?.data?.message || err.message));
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
    <Head title="Antigravity Dashboard" />

    <AuthenticatedLayout>
        <template #header>
            <div class="flex items-center justify-between">
                <h2 class="text-2xl font-bold leading-tight text-gray-800">
                    Swarms Overview
                </h2>
                <Link
                    :href="route('topics.create')"
                    class="inline-flex items-center px-4 py-2 bg-indigo-600 border border-transparent rounded-lg font-semibold text-xs text-white uppercase tracking-widest hover:bg-indigo-700 active:bg-indigo-900 focus:outline-none transition ease-in-out duration-150 shadow-sm"
                >
                    + New Topic Pipeline
                </Link>
            </div>
        </template>

        <div class="py-8">
            <div class="mx-auto max-w-7xl sm:px-6 lg:px-8 space-y-8">
                
                <!-- Parent Agent Configuration status bar -->
                <div class="overflow-hidden bg-white shadow-sm border border-gray-100 sm:rounded-xl p-6">
                    <div class="flex flex-col md:flex-row md:items-center justify-between gap-4">
                        <div class="flex items-center gap-4">
                            <span class="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl" :class="parentConfigured ? 'bg-green-100 text-green-700' : 'bg-amber-100 text-amber-700'">
                                <svg v-if="parentConfigured" class="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z" />
                                </svg>
                                <svg v-else class="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
                                </svg>
                            </span>
                            <div>
                                <h3 class="font-bold text-gray-900">
                                    Parent Management Agent: {{ parentConfigured ? 'Active & Configured' : 'Needs Configuration' }}
                                </h3>
                                <p class="text-sm text-gray-500">
                                    {{ parentConfigured ? `Powered by ${parentAgent.provider} (${parentAgent.model})` : 'The parent agent needs to be configured before it can route incoming prompts.' }}
                                </p>
                            </div>
                        </div>
                        <div>
                            <button
                                @click="editingParent = true"
                                class="inline-flex items-center px-4 py-2 border border-gray-300 rounded-lg text-sm font-semibold text-gray-700 bg-white hover:bg-gray-50 shadow-sm"
                            >
                                {{ parentConfigured ? 'Edit Configuration' : 'Configure Now' }}
                            </button>
                        </div>
                    </div>

                    <!-- Config inline drawer -->
                    <div v-if="editingParent" class="mt-6 border-t border-gray-100 pt-6">
                        <form @submit.prevent="saveParentAgent" class="space-y-4 max-w-2xl">
                            <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
                                <div>
                                    <label class="block text-xs font-bold text-gray-700 uppercase">Provider</label>
                                    <select v-model="parentForm.provider" class="mt-1 block w-full rounded-md border-gray-300 shadow-sm text-sm">
                                        <option v-for="prov in providers" :key="prov.value" :value="prov.value">{{ prov.name }}</option>
                                    </select>
                                </div>
                                <div>
                                    <label class="block text-xs font-bold text-gray-700 uppercase">Model</label>
                                    <input type="text" v-model="parentForm.model" class="mt-1 block w-full rounded-md border-gray-300 shadow-sm text-sm" required />
                                </div>
                            </div>
                            <div>
                                <label class="block text-xs font-bold text-gray-700 uppercase">Identity / Name</label>
                                <input type="text" v-model="parentForm.identity" class="mt-1 block w-full rounded-md border-gray-300 shadow-sm text-sm" required />
                            </div>
                            <div>
                                <label class="block text-xs font-bold text-gray-700 uppercase">Soul (Core System Prompt)</label>
                                <textarea v-model="parentForm.soul" rows="3" class="mt-1 block w-full rounded-md border-gray-300 shadow-sm text-sm" required></textarea>
                            </div>
                            <div>
                                <label class="block text-xs font-bold text-gray-700 uppercase">Personality Description</label>
                                <input type="text" v-model="parentForm.personality" class="mt-1 block w-full rounded-md border-gray-300 shadow-sm text-sm" />
                            </div>
                            <div class="flex gap-3 pt-2">
                                <button type="submit" class="px-4 py-2 bg-indigo-600 text-white rounded-md text-sm font-semibold hover:bg-indigo-700">Save Configuration</button>
                                <button type="button" @click="editingParent = false" class="px-4 py-2 bg-white border border-gray-300 text-gray-700 rounded-md text-sm font-semibold hover:bg-gray-50">Cancel</button>
                            </div>
                        </form>
                    </div>
                </div>

                <div class="grid grid-cols-1 gap-8 lg:grid-cols-3">
                    <!-- Topics Section -->
                    <div class="lg:col-span-2 space-y-6">
                        <h3 class="text-lg font-bold text-gray-900">Active Topics</h3>
                        <div v-if="topics.length > 0" class="grid grid-cols-1 gap-6 sm:grid-cols-2">
                            <div
                                v-for="topic in topics"
                                :key="topic.id"
                                class="flex flex-col justify-between overflow-hidden bg-white shadow-sm border border-gray-100 sm:rounded-xl p-6 hover:shadow-md hover:border-gray-200 transition duration-200"
                            >
                                <div>
                                    <div class="flex items-center justify-between mb-4">
                                        <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-bold uppercase tracking-wider" :class="
                                            topic.status === 'completed' ? 'bg-green-100 text-green-800' :
                                            topic.status === 'active' ? 'bg-blue-100 text-blue-800' :
                                            topic.status === 'failed' ? 'bg-red-100 text-red-800' :
                                            'bg-yellow-100 text-yellow-800'
                                        ">
                                            {{ topic.status || 'pending' }}
                                        </span>
                                        <span class="text-xs text-gray-400 font-semibold">{{ formatDate(topic.updated_at) }}</span>
                                    </div>
                                    <Link :href="`/topics/${topic.id}`" class="block">
                                        <h4 class="text-lg font-bold text-gray-900 hover:text-indigo-600 transition">{{ topic.title }}</h4>
                                    </Link>
                                    <p class="text-sm text-gray-500 mt-2 line-clamp-3">{{ topic.description }}</p>
                                    <div class="mt-4 p-3 bg-gray-50 border border-gray-100 rounded-lg">
                                        <span class="block text-xs font-bold text-gray-400 uppercase tracking-wider mb-1">Quick Summary</span>
                                        <p class="text-xs text-gray-600 line-clamp-3">{{ topic.quick_summary }}</p>
                                    </div>
                                </div>
                                <div class="mt-6 border-t border-gray-50 pt-4 flex items-center justify-between">
                                    <span class="text-xs text-gray-400 font-mono truncate max-w-[150px]">{{ topic.directory_path }}</span>
                                    <Link :href="`/topics/${topic.id}`" class="text-xs font-bold text-indigo-600 hover:text-indigo-800 transition">
                                        View Pipeline &rarr;
                                    </Link>
                                </div>
                            </div>
                        </div>
                        <div v-else class="text-center py-12 bg-white border border-gray-100 rounded-xl text-gray-500">
                            <p class="font-medium">No topics created yet.</p>
                            <Link :href="route('topics.create')" class="mt-2 inline-block text-sm text-indigo-600 hover:underline">Create your first topic now</Link>
                        </div>
                    </div>

                    <!-- Activity Feed Section -->
                    <div class="space-y-6">
                        <h3 class="text-lg font-bold text-gray-900">Global Activity Feed</h3>
                        <div class="bg-white shadow-sm border border-gray-100 sm:rounded-xl p-6">
                            <div v-if="recentTasks.length > 0" class="flow-root">
                                <ul role="list" class="-mb-8">
                                    <li v-for="(task, idx) in recentTasks" :key="task.id">
                                        <div class="relative pb-8">
                                            <span v-if="idx !== recentTasks.length - 1" class="absolute left-4 top-4 -ml-px h-full w-0.5 bg-gray-200" aria-hidden="true"></span>
                                            <div class="relative flex space-x-3">
                                                <div>
                                                    <span class="flex h-8 w-8 items-center justify-center rounded-full ring-8 ring-white" :class="
                                                        task.status === 'passed' ? 'bg-green-500 text-white' :
                                                        task.status === 'failed' ? 'bg-red-500 text-white' :
                                                        task.status === 'escalated' ? 'bg-rose-600 text-white' :
                                                        'bg-blue-500 text-white'
                                                    ">
                                                        <svg v-if="task.status === 'passed'" class="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M5 13l4 4L19 7" />
                                                        </svg>
                                                        <svg v-else-if="task.status === 'failed' || task.status === 'escalated'" class="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
                                                        </svg>
                                                        <svg v-else class="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
                                                        </svg>
                                                    </span>
                                                </div>
                                                <div class="flex-1 min-w-0">
                                                    <p class="text-sm font-semibold text-gray-900">
                                                        <Link :href="`/tasks/${task.id}`" class="hover:underline">{{ task.title }}</Link>
                                                        <span class="font-normal text-gray-500"> on </span>
                                                        <Link :href="`/topics/${task.topic?.id}`" class="hover:underline text-indigo-600">{{ task.topic?.title }}</Link>
                                                    </p>
                                                    <div class="mt-1 flex items-center justify-between text-xs text-gray-400">
                                                        <span>Worker: {{ task.sub_agent?.name || 'Unassigned' }}</span>
                                                        <span>{{ formatDate(task.updated_at) }}</span>
                                                    </div>
                                                </div>
                                            </div>
                                        </div>
                                    </li>
                                </ul>
                            </div>
                            <div v-else class="text-center py-6 text-sm text-gray-500">
                                No recent activity found.
                            </div>
                        </div>
                    </div>
                </div>

            </div>
        </div>
    </AuthenticatedLayout>
</template>
