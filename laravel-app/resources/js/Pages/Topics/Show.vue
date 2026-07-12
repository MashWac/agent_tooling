<script setup>
import { ref } from 'vue';
import AuthenticatedLayout from '@/Layouts/AuthenticatedLayout.vue';
import { Head, Link, router } from '@inertiajs/vue3';
import axios from 'axios';

const props = defineProps({
    topic: {
        type: Object,
        required: true
    },
    topicAgent: {
        type: [Object, null],
        required: true
    },
    subAgents: {
        type: Array,
        required: true
    },
    tasks: {
        type: Array,
        required: true
    },
    sessionDeltas: {
        type: Array,
        required: true
    }
});

// Task creation inline state
const showAddTask = ref(false);
const taskForm = ref({
    title: '',
    description: '',
    recurrence_interval: 'none',
    notify_only: false
});
const addTaskLoading = ref(false);
const addTaskError = ref('');

async function createTask() {
    if (!taskForm.value.title.trim() || !taskForm.value.description.trim()) return;
    addTaskLoading.value = true;
    addTaskError.value = '';

    try {
        await axios.post(`/api/topics/${props.topic.id}/tasks`, {
            title: taskForm.value.title,
            description: taskForm.value.description,
            status: 'pending',
            recurrence_interval: taskForm.value.recurrence_interval,
            notify_only: taskForm.value.notify_only
        });
        taskForm.value = { title: '', description: '', recurrence_interval: 'none', notify_only: false };
        showAddTask.value = false;
        // Refresh page data
        router.reload();
    } catch (err) {
        addTaskError.value = err.response?.data?.message || 'Failed to assign task.';
    } finally {
        addTaskLoading.value = false;
    }
}

// Provider and Model Choices
const providers = [
    { value: 'openai', name: 'OpenAI (Cloud)' },
    { value: 'claude', name: 'Anthropic Claude (Cloud)' },
    { value: 'nvidia', name: 'NVIDIA NIM (Cloud)' },
    { value: 'ollama', name: 'Ollama (Local)' },
    { value: 'gemini', name: 'Google Gemini (Cloud)' }
];

const modelsByProvider = {
    openai: [
        { value: 'gpt-4o-mini', name: 'gpt-4o-mini' },
        { value: 'gpt-4o', name: 'gpt-4o' },
        { value: 'gpt-4-turbo', name: 'gpt-4-turbo' },
        { value: 'custom', name: 'Custom...' }
    ],
    claude: [
        { value: 'claude-3-5-sonnet-latest', name: 'Claude 3.5 Sonnet' },
        { value: 'claude-3-5-haiku-latest', name: 'Claude 3.5 Haiku' },
        { value: 'claude-3-opus-latest', name: 'Claude 3 Opus' },
        { value: 'custom', name: 'Custom...' }
    ],
    nvidia: [
        { value: 'meta/llama-3.1-70b-instruct', name: 'meta/llama-3.1-70b-instruct' },
        { value: 'nvidia/llama-3.1-nemotron-70b-instruct', name: 'nvidia/llama-3.1-nemotron-70b-instruct' },
        { value: 'custom', name: 'Custom...' }
    ],
    ollama: [
        { value: 'llama3', name: 'llama3 (Default)' },
        { value: 'mistral', name: 'mistral' },
        { value: 'codellama', name: 'codellama' },
        { value: 'custom', name: 'Custom...' }
    ],
    gemini: [
        { value: 'gemini-1.5-pro', name: 'Gemini 1.5 Pro' },
        { value: 'gemini-1.5-flash', name: 'Gemini 1.5 Flash' },
        { value: 'custom', name: 'Custom...' }
    ]
};

function getFinalModel(provider, modelVal, customVal) {
    if (modelVal === 'custom') {
        return customVal || (provider === 'ollama' ? 'llama3' : 'gpt-4o-mini');
    }
    return modelVal;
}

// Sub-Agent creation inline state
const showAddSubAgent = ref(false);
const subAgentForm = ref({
    name: '',
    provider: 'openai',
    model: 'gpt-4o-mini',
    customModel: '',
    identity: '',
    personality: ''
});
const addSubAgentLoading = ref(false);
const addSubAgentError = ref('');

async function createSubAgent() {
    const finalModel = getFinalModel(subAgentForm.value.provider, subAgentForm.value.model, subAgentForm.value.customModel);
    if (!subAgentForm.value.name.trim() || !subAgentForm.value.provider.trim() || !finalModel.trim()) return;
    addSubAgentLoading.value = true;
    addSubAgentError.value = '';

    try {
        await axios.post(`/api/topics/${props.topic.id}/sub-agents`, {
            name: subAgentForm.value.name,
            provider: subAgentForm.value.provider,
            model: finalModel,
            identity: subAgentForm.value.identity,
            personality: subAgentForm.value.personality,
        });
        subAgentForm.value = { name: '', provider: 'openai', model: 'gpt-4o-mini', customModel: '', identity: '', personality: '' };
        showAddSubAgent.value = false;
        router.reload();
    } catch (err) {
        addSubAgentError.value = err.response?.data?.message || 'Failed to create sub-agent.';
    } finally {
        addSubAgentLoading.value = false;
    }
}

async function deleteTask(taskId) {
    if (!confirm('Are you sure you want to cancel/delete this task?')) return;
    try {
        await axios.delete(`/api/tasks/${taskId}`);
        router.reload();
    } catch (err) {
        alert('Failed to delete task: ' + (err.response?.data?.message || err.message));
    }
}

// Trigger Python API dispatcher for Topic Pipeline execution
const pipelineRunning = ref(false);
async function runPipeline() {
    pipelineRunning.value = true;
    try {
        const res = await axios.post(`/api/topics/${props.topic.id}/run`);
        alert(res.data.message || 'Swarm pipeline execution started successfully!');
        router.reload();
    } catch (err) {
        console.error(err);
        alert('Failed to run swarm pipeline: ' + (err.response?.data?.message || err.message));
    } finally {
        pipelineRunning.value = false;
    }
}

async function deleteSubAgent(subAgentId) {
    if (!confirm('Are you sure you want to delete this sub-agent?')) return;
    try {
        await axios.delete(`/api/sub-agents/${subAgentId}`);
        router.reload();
    } catch (err) {
        alert('Failed to delete sub-agent: ' + (err.response?.data?.message || err.message));
    }
}

async function deleteTopic() {
    if (!confirm('WARNING: This will permanently delete this topic swarm, including the Topic Agent, all specialist workers, task logs, test cases, and session summaries. This action cannot be undone. Are you sure you want to proceed?')) return;
    try {
        await axios.delete(`/api/topics/${props.topic.id}`);
        router.visit('/dashboard');
    } catch (err) {
        alert('Failed to delete topic: ' + (err.response?.data?.message || err.message));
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

// Chat functionality
const chatHistory = ref([]);
const currentChatMessage = ref('');
const isChatLoading = ref(false);

async function sendChatMessage() {
    if (!currentChatMessage.value.trim() || isChatLoading.value) return;
    
    const userMsg = currentChatMessage.value.trim();
    chatHistory.value.push({ role: 'user', content: userMsg });
    currentChatMessage.value = '';
    isChatLoading.value = true;
    
    try {
        const res = await axios.post(`/api/topics/${props.topic.id}/chat`, {
            message: userMsg,
            history: chatHistory.value.slice(0, -1)
        });
        
        chatHistory.value.push({ role: 'agent', content: res.data.response });
    } catch (err) {
        console.error(err);
        chatHistory.value.push({ role: 'agent', content: 'Error: Could not connect to Topic Agent.' });
    } finally {
        isChatLoading.value = false;
    }
}
</script>

<template>
    <Head :title="topic.title" />

    <AuthenticatedLayout>
        <template #header>
            <div class="flex flex-col md:flex-row md:items-center justify-between gap-4">
                <div>
                    <div class="flex items-center gap-3">
                        <Link href="/dashboard" class="text-sm font-semibold text-indigo-600 hover:text-indigo-800 transition">
                            &larr; Back to Swarms
                        </Link>
                        <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-bold uppercase bg-blue-100 text-blue-800">
                            {{ topic.status || 'active' }}
                        </span>
                    </div>
                    <h2 class="text-3xl font-extrabold leading-tight text-gray-900 mt-1">
                        {{ topic.title }}
                    </h2>
                </div>
                <div class="flex gap-3">
                    <button
                        @click="showAddTask = !showAddTask"
                        class="inline-flex items-center px-4 py-2 bg-indigo-600 hover:bg-indigo-700 text-white rounded-lg text-sm font-semibold shadow-sm transition"
                    >
                        Assign New Task
                    </button>
                    <button
                        @click="runPipeline"
                        :disabled="pipelineRunning"
                        class="inline-flex items-center px-4 py-2 bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 text-white rounded-lg text-sm font-semibold shadow-sm transition"
                    >
                        {{ pipelineRunning ? 'Running Swarm...' : 'Run Swarm Pipeline' }}
                    </button>
                    <button
                        @click="deleteTopic"
                        class="inline-flex items-center px-4 py-2 bg-red-600 hover:bg-red-700 text-white rounded-lg text-sm font-semibold shadow-sm transition"
                    >
                        Delete Swarm
                    </button>
                </div>
            </div>
        </template>

        <div class="py-8">
            <div class="mx-auto max-w-7xl sm:px-6 lg:px-8 space-y-8">
                <!-- Topic metadata & Coordinator summary -->
                <div class="grid grid-cols-1 lg:grid-cols-3 gap-8">
                    <!-- General details card -->
                    <div class="lg:col-span-2 space-y-6">
                        <div class="bg-white shadow-sm border border-gray-100 sm:rounded-xl p-6">
                            <h3 class="text-lg font-bold text-gray-900 mb-2">Detailed Topic Summary</h3>
                            <div class="prose max-w-none text-sm text-gray-600 whitespace-pre-wrap leading-relaxed bg-gray-50/50 p-4 border border-gray-100 rounded-lg font-sans">
                                {{ topicAgent?.detailed_summary || 'No detailed summary has been written by the Topic Agent yet.' }}
                            </div>
                        </div>

                        <!-- Task list table -->
                        <div class="bg-white shadow-sm border border-gray-100 sm:rounded-xl p-6">
                            <div class="flex items-center justify-between mb-4">
                                <h3 class="text-lg font-bold text-gray-900">Task Log</h3>
                                <span class="text-xs bg-gray-100 px-2.5 py-1 rounded-md font-semibold text-gray-500">
                                    {{ tasks.length }} Tasks Total
                                </span>
                            </div>

                            <div v-if="tasks.length > 0" class="overflow-x-auto">
                                <table class="min-w-full divide-y divide-gray-200">
                                    <thead>
                                        <tr class="bg-gray-50">
                                            <th class="px-6 py-3 text-left text-xs font-bold text-gray-400 uppercase tracking-wider">Title</th>
                                            <th class="px-6 py-3 text-left text-xs font-bold text-gray-400 uppercase tracking-wider">Specialist</th>
                                            <th class="px-6 py-3 text-left text-xs font-bold text-gray-400 uppercase tracking-wider">Retries</th>
                                            <th class="px-6 py-3 text-left text-xs font-bold text-gray-400 uppercase tracking-wider">Status</th>
                                            <th class="px-6 py-3 text-left text-xs font-bold text-gray-400 uppercase tracking-wider">Assigned At</th>
                                            <th class="px-6 py-3"></th>
                                        </tr>
                                    </thead>
                                    <tbody class="bg-white divide-y divide-gray-150">
                                        <tr v-for="task in tasks" :key="task.id" class="hover:bg-gray-50/50 transition">
                                            <td class="px-6 py-4 whitespace-nowrap">
                                                <div class="text-sm font-bold text-gray-900 truncate max-w-[200px]">{{ task.title }}</div>
                                                <div class="text-xs text-gray-500 truncate max-w-[200px]">{{ task.description }}</div>
                                                <div class="mt-1 flex gap-1">
                                                    <span v-if="task.recurrence_interval !== 'none'" class="inline-flex items-center px-2 py-0.5 rounded text-[10px] font-bold bg-purple-100 text-purple-800 uppercase">
                                                        {{ task.recurrence_interval }}
                                                    </span>
                                                    <span v-if="task.notify_only" class="inline-flex items-center px-2 py-0.5 rounded text-[10px] font-bold bg-orange-100 text-orange-800 uppercase">
                                                        Notify Only
                                                    </span>
                                                </div>
                                            </td>
                                            <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-600">
                                                <span v-if="task.sub_agent">
                                                    <Link :href="`/agents/sub/${task.sub_agent.id}`" class="text-indigo-600 hover:underline">
                                                        {{ task.sub_agent.name }}
                                                    </Link>
                                                </span>
                                                <span v-else class="text-gray-400 italic">Unassigned</span>
                                            </td>
                                            <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-600">
                                                <span :class="task.retry_count > 0 ? 'text-amber-600 font-bold' : ''">{{ task.retry_count }}/3</span>
                                            </td>
                                            <td class="px-6 py-4 whitespace-nowrap">
                                                <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-bold uppercase" :class="
                                                    task.status === 'passed' ? 'bg-green-100 text-green-800' :
                                                    task.status === 'failed' ? 'bg-red-100 text-red-800' :
                                                    task.status === 'escalated' ? 'bg-rose-100 text-rose-800 ring-1 ring-rose-500/20' :
                                                    task.status === 'in_progress' ? 'bg-blue-100 text-blue-800 animate-pulse' :
                                                    'bg-gray-100 text-gray-800'
                                                ">
                                                    {{ task.status }}
                                                </span>
                                            </td>
                                            <td class="px-6 py-4 whitespace-nowrap text-xs text-gray-500 font-semibold">
                                                {{ formatDate(task.created_at) }}
                                            </td>
                                            <td class="px-6 py-4 whitespace-nowrap text-right text-sm font-semibold">
                                                <Link :href="`/tasks/${task.id}`" class="text-indigo-600 hover:text-indigo-900 mr-3">
                                                    Inspect
                                                </Link>
                                                <button @click="deleteTask(task.id)" class="text-red-600 hover:text-red-900">
                                                    Cancel
                                                </button>
                                            </td>
                                        </tr>
                                    </tbody>
                                </table>
                            </div>
                            <div v-else class="text-center py-8 text-gray-500 text-sm">
                                No tasks have been assigned to this topic pipeline yet.
                            </div>
                        </div>
                    </div>

                    <!-- Side pane (Roster & Configs) -->
                    <div class="space-y-6">
                        <!-- Topic Agent config card -->
                        <div v-if="topicAgent" class="bg-white shadow-sm border border-gray-100 sm:rounded-xl p-6">
                            <div class="flex items-center justify-between mb-3">
                                <h3 class="text-lg font-bold text-gray-900">Topic Coordinator</h3>
                                <Link :href="`/agents/topic/${topicAgent.id}?edit=true`" class="text-xs font-bold text-indigo-600 hover:text-indigo-800 transition">
                                    Edit Coordinator
                                </Link>
                            </div>
                            <div class="space-y-3">
                                <div>
                                    <span class="block text-xs font-bold text-gray-400 uppercase tracking-wider">Identity</span>
                                    <span class="text-sm font-bold text-gray-900">{{ topicAgent.identity || 'Topic Coordinator' }}</span>
                                </div>
                                <div class="grid grid-cols-2 gap-2">
                                    <div>
                                        <span class="block text-xs font-bold text-gray-400 uppercase tracking-wider">Provider</span>
                                        <span class="text-xs bg-gray-100 text-gray-800 px-2 py-0.5 rounded font-semibold">{{ topicAgent.provider }}</span>
                                    </div>
                                    <div>
                                        <span class="block text-xs font-bold text-gray-400 uppercase tracking-wider">Model</span>
                                        <span class="text-xs bg-indigo-50 text-indigo-700 px-2 py-0.5 rounded font-semibold truncate block">{{ topicAgent.model }}</span>
                                    </div>
                                </div>
                                <div>
                                    <span class="block text-xs font-bold text-gray-400 uppercase tracking-wider">Personality traits</span>
                                    <span class="text-xs text-gray-600 block leading-relaxed">{{ topicAgent.personality }}</span>
                                </div>
                                <div class="pt-2">
                                    <Link :href="`/agents/topic/${topicAgent.id}`" class="text-xs font-bold text-indigo-600 hover:underline">
                                        View Coordinator Profile &rarr;
                                    </Link>
                                </div>
                            </div>
                        </div>

                        <!-- Sub-Agent Roster card -->
                        <div class="bg-white shadow-sm border border-gray-100 sm:rounded-xl p-6">
                            <div class="flex items-center justify-between mb-3">
                                <h3 class="text-lg font-bold text-gray-900">Specialist Workers</h3>
                                <button @click="showAddSubAgent = true" class="text-xs font-bold text-indigo-600 hover:text-indigo-800 transition">
                                    + Add Worker
                                </button>
                            </div>
                            <div v-if="subAgents.length > 0" class="space-y-4 divide-y divide-gray-100">
                                <div v-for="sub in subAgents" :key="sub.id" class="pt-3 first:pt-0">
                                    <div class="flex items-center justify-between">
                                        <Link :href="`/agents/sub/${sub.id}`" class="text-sm font-bold text-gray-900 hover:text-indigo-600 transition">
                                            {{ sub.name }}
                                        </Link>
                                        <div class="flex items-center gap-2">
                                            <span class="text-[10px] font-semibold bg-gray-100 text-gray-500 px-2 py-0.5 rounded">
                                                {{ sub.provider }}
                                            </span>
                                            <Link :href="`/agents/sub/${sub.id}?edit=true`" class="text-xs font-bold text-indigo-600 hover:text-indigo-800 transition">
                                                Edit
                                            </Link>
                                            <button @click="deleteSubAgent(sub.id)" class="text-xs font-bold text-red-600 hover:text-red-800 transition">
                                                Delete
                                            </button>
                                        </div>
                                    </div>
                                    <p class="text-xs text-gray-500 mt-1 line-clamp-2">{{ sub.identity }} - {{ sub.personality }}</p>
                                    <div class="mt-2 flex flex-wrap gap-1">
                                        <span v-for="skill in sub.skills" :key="skill" class="bg-indigo-50 text-indigo-700 text-[10px] px-2 py-0.5 rounded-full font-semibold">
                                            {{ skill }}
                                        </span>
                                    </div>
                                </div>
                            </div>
                            <div v-else class="text-center py-4 text-xs text-gray-500">
                                No workers assigned to this coordinator.
                            </div>
                        </div>

                        <!-- Session Delta History card -->
                        <div class="bg-white shadow-sm border border-gray-100 sm:rounded-xl p-6">
                            <h3 class="text-lg font-bold text-gray-900 mb-3">Session Deltas</h3>
                            <div v-if="sessionDeltas.length > 0" class="space-y-3">
                                <div v-for="delta in sessionDeltas" :key="delta.id" class="p-3 bg-gray-50 border border-gray-100 rounded-lg">
                                    <div class="flex justify-between text-xs text-gray-400 font-bold mb-1">
                                        <span>Session #{{ delta.session_number }}</span>
                                        <span>{{ formatDate(delta.created_at) }}</span>
                                    </div>
                                    <p class="text-xs text-gray-700 whitespace-pre-line leading-relaxed">{{ delta.changes_summary }}</p>
                                </div>
                            </div>
                            <div v-else class="text-center py-4 text-xs text-gray-500">
                                No session deltas have been recorded yet.
                            </div>
                        </div>

                        <!-- Chat Interface -->
                        <div class="bg-white shadow-sm border border-gray-100 sm:rounded-xl p-6 flex flex-col h-[400px]">
                            <h3 class="text-lg font-bold text-gray-900 mb-3 flex items-center gap-2">
                                <span class="w-2 h-2 rounded-full bg-green-500"></span>
                                Chat with Topic Agent
                            </h3>
                            
                            <div class="flex-1 overflow-y-auto mb-4 space-y-3 pr-2">
                                <div v-if="chatHistory.length === 0" class="text-center text-xs text-gray-500 my-4">
                                    Send a message to start conversing with the Topic Agent.
                                </div>
                                <div v-for="(msg, index) in chatHistory" :key="index" :class="['flex flex-col', msg.role === 'user' ? 'items-end' : 'items-start']">
                                    <span class="text-[10px] font-semibold text-gray-400 mb-1 px-1">{{ msg.role === 'user' ? 'You' : 'Topic Agent' }}</span>
                                    <div :class="['text-sm p-3 rounded-xl max-w-[90%]', msg.role === 'user' ? 'bg-indigo-600 text-white' : 'bg-gray-100 text-gray-800 whitespace-pre-wrap']">
                                        {{ msg.content }}
                                    </div>
                                </div>
                                <div v-if="isChatLoading" class="flex flex-col items-start">
                                    <span class="text-[10px] font-semibold text-gray-400 mb-1 px-1">Topic Agent</span>
                                    <div class="text-sm p-3 rounded-xl bg-gray-100 text-gray-800">
                                        <span class="animate-pulse">Typing...</span>
                                    </div>
                                </div>
                            </div>
                            
                            <form @submit.prevent="sendChatMessage" class="mt-auto relative">
                                <input
                                    type="text"
                                    v-model="currentChatMessage"
                                    placeholder="Type a message..."
                                    class="w-full pl-3 pr-12 py-2 border border-gray-300 rounded-lg text-sm focus:border-indigo-500 focus:ring-indigo-500"
                                    :disabled="isChatLoading"
                                />
                                <button type="submit" :disabled="isChatLoading" class="absolute right-1.5 top-1.5 p-1 text-white bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 rounded-md shadow-sm transition">
                                    <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="w-4 h-4">
                                        <path stroke-linecap="round" stroke-linejoin="round" d="M6 12L3.269 3.126A59.768 59.768 0 0121.485 12 59.77 59.77 0 013.27 20.876L5.999 12zm0 0h7.5" />
                                    </svg>
                                </button>
                            </form>
                        </div>
                    </div>
                </div>

                <!-- Add Task Modal/Drawer Overlay -->
                <div v-if="showAddTask" class="fixed inset-0 z-50 flex items-center justify-center bg-gray-900/50 backdrop-blur-sm p-4">
                    <div class="bg-white w-full max-w-lg rounded-2xl shadow-2xl border border-gray-100 overflow-hidden transform transition-all p-6">
                        <div class="flex items-center justify-between pb-4 border-b border-gray-100">
                            <h3 class="text-lg font-bold text-gray-900">Assign New Task to Swarm</h3>
                            <button @click="showAddTask = false" class="text-gray-400 hover:text-gray-600 text-2xl font-bold">&times;</button>
                        </div>
                        <form @submit.prevent="createTask" class="space-y-4 pt-4">
                            <div v-if="addTaskError" class="p-3 bg-red-50 border border-red-200 text-xs text-red-600 rounded-md font-semibold">
                                {{ addTaskError }}
                            </div>
                            <div>
                                <label for="task_title" class="block text-sm font-semibold text-gray-700">Task Title</label>
                                <input
                                    type="text"
                                    id="task_title"
                                    v-model="taskForm.title"
                                    placeholder="e.g. Generate README files"
                                    class="mt-1 block w-full rounded-lg border-gray-300 shadow-sm text-sm focus:border-indigo-500 focus:ring-indigo-500"
                                    required
                                />
                            </div>
                            <div>
                                <label for="task_desc" class="block text-sm font-semibold text-gray-700">Instruction details</label>
                                <textarea
                                    id="task_desc"
                                    v-model="taskForm.description"
                                    rows="4"
                                    placeholder="Detail step-by-step requirements for the swarm to implement..."
                                    class="mt-1 block w-full rounded-lg border-gray-300 shadow-sm text-sm focus:border-indigo-500 focus:ring-indigo-500"
                                    required
                                ></textarea>
                            </div>
                            <div class="grid grid-cols-2 gap-4">
                                <div>
                                    <label for="recurrence_interval" class="block text-sm font-semibold text-gray-700">Recurrence</label>
                                    <select
                                        id="recurrence_interval"
                                        v-model="taskForm.recurrence_interval"
                                        class="mt-1 block w-full rounded-lg border-gray-300 shadow-sm text-sm focus:border-indigo-500 focus:ring-indigo-500"
                                    >
                                        <option value="none">None (One-time)</option>
                                        <option value="daily">Daily</option>
                                        <option value="weekly">Weekly</option>
                                        <option value="monthly">Monthly</option>
                                    </select>
                                </div>
                                <div class="flex items-center pt-6">
                                    <input
                                        type="checkbox"
                                        id="notify_only"
                                        v-model="taskForm.notify_only"
                                        class="h-4 w-4 rounded border-gray-300 text-indigo-600 focus:ring-indigo-600"
                                    />
                                    <label for="notify_only" class="ml-2 block text-sm text-gray-900 font-semibold">
                                        Notify only (Send to Escalation Inbox)
                                    </label>
                                </div>
                            </div>
                            <div class="flex justify-end gap-3 pt-4 border-t border-gray-100">
                                <button type="button" @click="showAddTask = false" class="px-4 py-2 bg-white border border-gray-300 text-gray-700 text-sm font-semibold rounded-md hover:bg-gray-50">
                                    Cancel
                                </button>
                                <button type="submit" :disabled="addTaskLoading" class="px-5 py-2 bg-indigo-600 text-white text-sm font-semibold rounded-md hover:bg-indigo-700 shadow disabled:opacity-50">
                                    {{ addTaskLoading ? 'Assigning...' : 'Assign Task' }}
                                </button>
                            </div>
                        </form>
                    </div>
                </div>

                <!-- Add Sub-Agent Modal -->
                <div v-if="showAddSubAgent" class="fixed inset-0 z-50 flex items-center justify-center bg-gray-900/50 backdrop-blur-sm p-4">
                    <div class="bg-white w-full max-w-lg rounded-2xl shadow-2xl border border-gray-100 overflow-hidden transform transition-all p-6">
                        <div class="flex items-center justify-between pb-4 border-b border-gray-100">
                            <h3 class="text-lg font-bold text-gray-900">Create New Specialist Worker</h3>
                            <button @click="showAddSubAgent = false" class="text-gray-400 hover:text-gray-600 text-2xl font-bold">&times;</button>
                        </div>
                        <form @submit.prevent="createSubAgent" class="space-y-4 pt-4">
                            <div v-if="addSubAgentError" class="p-3 bg-red-50 border border-red-200 text-xs text-red-600 rounded-md font-semibold">
                                {{ addSubAgentError }}
                            </div>
                            <div>
                                <label class="block text-sm font-semibold text-gray-700">Worker Name</label>
                                <input
                                    type="text"
                                    v-model="subAgentForm.name"
                                    placeholder="e.g. Documentation Writer"
                                    class="mt-1 block w-full rounded-lg border-gray-300 shadow-sm text-sm focus:border-indigo-500 focus:ring-indigo-500"
                                    required
                                />
                            </div>
                            <div class="grid grid-cols-2 gap-4">
                                <div>
                                    <label class="block text-sm font-semibold text-gray-700">Provider</label>
                                    <select
                                        v-model="subAgentForm.provider"
                                        @change="subAgentForm.model = modelsByProvider[subAgentForm.provider][0].value"
                                        class="mt-1 block w-full rounded-lg border-gray-300 shadow-sm text-sm focus:border-indigo-500 focus:ring-indigo-500"
                                    >
                                        <option v-for="prov in providers" :key="prov.value" :value="prov.value">
                                            {{ prov.name }}
                                        </option>
                                    </select>
                                </div>
                                <div>
                                    <label class="block text-sm font-semibold text-gray-700">Model</label>
                                    <select
                                        v-model="subAgentForm.model"
                                        class="mt-1 block w-full rounded-lg border-gray-300 shadow-sm text-sm focus:border-indigo-500 focus:ring-indigo-500"
                                    >
                                        <option v-for="m in modelsByProvider[subAgentForm.provider]" :key="m.value" :value="m.value">
                                            {{ m.name }}
                                        </option>
                                    </select>
                                </div>
                            </div>
                            <div v-if="subAgentForm.model === 'custom'">
                                <label class="block text-sm font-semibold text-gray-700">Custom Model Name</label>
                                <input
                                    type="text"
                                    v-model="subAgentForm.customModel"
                                    placeholder="e.g. gpt-4o-mini"
                                    class="mt-1 block w-full rounded-lg border-gray-300 shadow-sm text-sm focus:border-indigo-500 focus:ring-indigo-500"
                                    required
                                />
                            </div>
                            <div>
                                <label class="block text-sm font-semibold text-gray-700">Identity / Role</label>
                                <textarea
                                    v-model="subAgentForm.identity"
                                    rows="2"
                                    placeholder="You are an expert technical writer..."
                                    class="mt-1 block w-full rounded-lg border-gray-300 shadow-sm text-sm focus:border-indigo-500 focus:ring-indigo-500"
                                ></textarea>
                            </div>
                            <div class="flex justify-end gap-3 pt-4 border-t border-gray-100">
                                <button type="button" @click="showAddSubAgent = false" class="px-4 py-2 bg-white border border-gray-300 text-gray-700 text-sm font-semibold rounded-md hover:bg-gray-50">
                                    Cancel
                                </button>
                                <button type="submit" :disabled="addSubAgentLoading" class="px-5 py-2 bg-indigo-600 text-white text-sm font-semibold rounded-md hover:bg-indigo-700 shadow disabled:opacity-50">
                                    {{ addSubAgentLoading ? 'Creating...' : 'Create Worker' }}
                                </button>
                            </div>
                        </form>
                    </div>
                </div>

            </div>
        </div>
    </AuthenticatedLayout>
</template>
