<script setup>
import { ref } from 'vue';
import AuthenticatedLayout from '@/Layouts/AuthenticatedLayout.vue';
import { Head, Link } from '@inertiajs/vue3';
import axios from 'axios';

const props = defineProps({
    agentType: {
        type: String,
        required: true
    },
    agent: {
        type: Object,
        required: true
    },
    metrics: {
        type: Object,
        required: true
    },
    tasks: {
        type: Array,
        required: true
    },
    availableTools: {
        type: Array,
        default: () => []
    }
});

const form = ref({
    name: props.agent.name || '',
    provider: props.agent.provider || 'openai',
    model: props.agent.model || '',
    identity: props.agent.identity || '',
    soul: props.agent.soul || '',
    personality: props.agent.personality || '',
    skills: props.agent.skills ? props.agent.skills.join(', ') : '',
    tools: props.agent.tools || [],
});

const providers = [
    { value: 'openai', name: 'OpenAI (Cloud)' },
    { value: 'claude', name: 'Anthropic Claude (Cloud)' },
    { value: 'nvidia', name: 'NVIDIA NIM (Cloud)' },
    { value: 'ollama', name: 'Ollama (Local)' },
    { value: 'gemini', name: 'Google Gemini (Cloud)' }
];

const newToolName = ref('');
const createToolLoading = ref(false);
const localAvailableTools = ref([...props.availableTools]);

async function createNewTool() {
    const val = newToolName.value.trim();
    if (!val) return;
    createToolLoading.value = true;
    try {
        const res = await axios.post('/api/available-tools', { name: val });
        localAvailableTools.value.push(res.data);
        form.value.tools.push(res.data.name);
        newToolName.value = '';
    } catch (err) {
        alert(err.response?.data?.message || 'Failed to create tool.');
    } finally {
        createToolLoading.value = false;
    }
}

const saveLoading = ref(false);
const saveError = ref('');

async function saveAgent() {
    saveLoading.value = true;
    saveError.value = '';
    try {
        let endpoint = '';
        if (props.agentType === 'parent') {
            endpoint = '/api/parent-agent';
        } else if (props.agentType === 'topic') {
            endpoint = `/api/topic-agents/${props.agent.id}`;
        } else if (props.agentType === 'sub') {
            endpoint = `/api/sub-agents/${props.agent.id}`;
        }

        const data = {
            model: form.value.model,
            provider: form.value.provider,
            identity: form.value.identity,
            soul: form.value.soul,
            personality: form.value.personality,
        };

        if (props.agentType === 'sub') {
            data.name = form.value.name;
            data.skills = form.value.skills.split(',').map(s => s.trim()).filter(Boolean);
            data.tools = form.value.tools;
        }

        await axios.put(endpoint, data);
        window.location.reload();
    } catch (err) {
        saveError.value = err.response?.data?.message || err.message || 'Failed to update agent.';
    } finally {
        saveLoading.value = false;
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
    <Head :title="agent.name" />

    <AuthenticatedLayout>
        <template #header>
            <div>
                <div class="flex items-center gap-3">
                    <Link href="/dashboard" class="text-sm font-semibold text-indigo-600 hover:text-indigo-800 transition font-sans">
                        &larr; Back to Dashboard
                    </Link>
                    <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-bold uppercase" :class="
                        agentType === 'parent' ? 'bg-purple-100 text-purple-800' :
                        agentType === 'topic' ? 'bg-blue-100 text-blue-800' :
                        'bg-teal-100 text-teal-800'
                    ">
                        {{ agentType }} agent
                    </span>
                </div>
                <h2 class="text-3xl font-extrabold leading-tight text-gray-900 mt-1 font-sans">
                    {{ agent.name }}
                </h2>
            </div>
        </template>

        <div class="py-8">
            <div class="mx-auto max-w-7xl sm:px-6 lg:px-8 space-y-8">
                <!-- Agent Stats row -->
                <div class="grid grid-cols-1 gap-5 sm:grid-cols-4">
                    <div class="bg-white overflow-hidden shadow-sm border border-gray-100 rounded-xl p-5">
                        <div class="text-xs font-bold text-gray-400 uppercase tracking-wider">Total Tasks</div>
                        <div class="mt-2 text-3xl font-extrabold text-gray-900">{{ metrics.total_tasks }}</div>
                    </div>
                    <div class="bg-white overflow-hidden shadow-sm border border-gray-100 rounded-xl p-5">
                        <div class="text-xs font-bold text-gray-400 uppercase tracking-wider">Pass Rate</div>
                        <div class="mt-2 text-3xl font-extrabold text-green-600">{{ metrics.pass_rate }}%</div>
                    </div>
                    <div class="bg-white overflow-hidden shadow-sm border border-gray-100 rounded-xl p-5">
                        <div class="text-xs font-bold text-gray-400 uppercase tracking-wider">Average Retries</div>
                        <div class="mt-2 text-3xl font-extrabold text-amber-500">{{ metrics.avg_retries }}</div>
                    </div>
                    <div class="bg-white overflow-hidden shadow-sm border border-gray-100 rounded-xl p-5">
                        <div class="text-xs font-bold text-gray-400 uppercase tracking-wider">Escalated Tasks</div>
                        <div class="mt-2 text-3xl font-extrabold text-rose-600">{{ metrics.escalated_tasks }}</div>
                    </div>
                </div>

                <!-- Main Layout -->
                <div class="grid grid-cols-1 lg:grid-cols-3 gap-8">
                    <!-- Persona configuration card stack -->
                    <div class="lg:col-span-1 space-y-6">
                        <!-- Agent Persona Details Card (Always visible read-only) -->
                        <div class="bg-white shadow-sm border border-gray-100 rounded-xl p-6 space-y-5">
                            <h3 class="text-lg font-bold text-gray-900">Agent Persona</h3>
                            
                            <div class="space-y-5">
                                <div>
                                    <span class="block text-xs font-bold text-gray-400 uppercase tracking-wider">Identity</span>
                                    <p class="text-sm font-semibold text-gray-800 mt-1">{{ agent.identity || 'Undefined' }}</p>
                                </div>

                                <div>
                                    <span class="block text-xs font-bold text-gray-400 uppercase tracking-wider">Model / Provider</span>
                                    <p class="text-sm text-gray-800 mt-1">
                                        <span class="bg-indigo-50 text-indigo-700 font-bold px-2 py-0.5 rounded text-xs border border-indigo-100">
                                            {{ agent.provider }}
                                        </span>
                                        <span class="ml-2 font-mono text-xs text-gray-600">
                                            {{ agent.model }}
                                        </span>
                                    </p>
                                </div>

                                <div>
                                    <span class="block text-xs font-bold text-gray-400 uppercase tracking-wider">Soul</span>
                                    <div class="text-xs text-gray-600 whitespace-pre-wrap leading-relaxed mt-1 bg-gray-50 border border-gray-100 rounded-lg p-3 font-sans">
                                        {{ agent.soul || 'No soul directive configured.' }}
                                    </div>
                                </div>

                                <div>
                                    <span class="block text-xs font-bold text-gray-400 uppercase tracking-wider">Personality Description</span>
                                    <p class="text-xs text-gray-600 mt-1 leading-relaxed">{{ agent.personality || 'Neutral and focused.' }}</p>
                                </div>
                            </div>

                            <!-- Skills and tools if present (for sub-agents) -->
                            <div v-if="agentType === 'sub'" class="space-y-4 pt-4 border-t border-gray-100">
                                <div>
                                    <span class="block text-xs font-bold text-gray-400 uppercase tracking-wider">Skills</span>
                                    <div class="mt-2 flex flex-wrap gap-1.5">
                                        <span v-for="skill in agent.skills" :key="skill" class="bg-indigo-50 text-indigo-700 text-xs px-2.5 py-0.5 rounded-full font-bold">
                                            {{ skill }}
                                        </span>
                                    </div>
                                </div>
                                <div>
                                    <span class="block text-xs font-bold text-gray-400 uppercase tracking-wider">Tools</span>
                                    <div class="mt-2 flex flex-wrap gap-1.5">
                                        <span v-for="tool in agent.tools" :key="tool" class="bg-gray-100 text-gray-700 border border-gray-200 text-xs px-2.5 py-0.5 rounded font-mono">
                                            {{ tool }}
                                        </span>
                                    </div>
                                </div>
                            </div>
                        </div>

                        <!-- Edit Configuration Card (Always visible under the persona card) -->
                        <div class="bg-white shadow-sm border border-gray-100 rounded-xl p-6 space-y-5">
                            <h3 class="text-lg font-bold text-gray-900">Edit Configuration</h3>

                            <div v-if="saveError" class="p-3 bg-red-50 border border-red-200 text-xs text-red-600 rounded-md font-semibold">
                                {{ saveError }}
                            </div>

                            <form @submit.prevent="saveAgent" class="space-y-4">
                                <div v-if="agentType === 'sub'">
                                    <label class="block text-xs font-bold text-gray-700 uppercase">Worker Name</label>
                                    <input type="text" v-model="form.name" class="mt-1 block w-full rounded-md border-gray-300 shadow-sm text-sm" required />
                                </div>
                                <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
                                    <div>
                                        <label class="block text-xs font-bold text-gray-700 uppercase">Provider</label>
                                        <select v-model="form.provider" class="mt-1 block w-full rounded-md border-gray-300 shadow-sm text-sm">
                                            <option v-for="prov in providers" :key="prov.value" :value="prov.value">{{ prov.name }}</option>
                                        </select>
                                    </div>
                                    <div>
                                        <label class="block text-xs font-bold text-gray-700 uppercase">Model</label>
                                        <input type="text" v-model="form.model" class="mt-1 block w-full rounded-md border-gray-300 shadow-sm text-sm" required />
                                    </div>
                                </div>
                                <div>
                                    <label class="block text-xs font-bold text-gray-700 uppercase">Identity / Role Description</label>
                                    <input type="text" v-model="form.identity" class="mt-1 block w-full rounded-md border-gray-300 shadow-sm text-sm" required />
                                </div>
                                <div>
                                    <label class="block text-xs font-bold text-gray-700 uppercase">Soul (Core System Prompt)</label>
                                    <textarea v-model="form.soul" rows="4" class="mt-1 block w-full rounded-md border-gray-300 shadow-sm text-sm font-sans" required></textarea>
                                </div>
                                <div>
                                    <label class="block text-xs font-bold text-gray-700 uppercase">Personality Description</label>
                                    <input type="text" v-model="form.personality" class="mt-1 block w-full rounded-md border-gray-300 shadow-sm text-sm" />
                                </div>
                                <div v-if="agentType === 'sub'" class="space-y-4 pt-2">
                                    <div>
                                        <label class="block text-xs font-bold text-gray-700 uppercase mb-2">Capabilities / Tools</label>
                                        <div class="space-y-3 bg-gray-50 border border-gray-200 rounded-lg p-3">
                                            <div class="grid grid-cols-1 sm:grid-cols-2 gap-2 max-h-48 overflow-y-auto pr-2">
                                                <div v-for="tool in localAvailableTools" :key="tool.id" class="flex items-center gap-2">
                                                    <input
                                                        type="checkbox"
                                                        :id="`tool-${tool.id}`"
                                                        :value="tool.name"
                                                        v-model="form.tools"
                                                        class="rounded border-gray-300 text-indigo-600 focus:ring-indigo-500"
                                                    />
                                                    <label :for="`tool-${tool.id}`" class="text-xs font-mono text-gray-700 cursor-pointer">
                                                        {{ tool.name }}
                                                    </label>
                                                </div>
                                                <div v-if="localAvailableTools.length === 0" class="text-xs text-gray-400">
                                                    No tools in the database.
                                                </div>
                                            </div>
                                            <div class="pt-3 border-t border-gray-200 flex gap-2">
                                                <input
                                                    type="text"
                                                    v-model="newToolName"
                                                    placeholder="Add new tool to system..."
                                                    class="block w-full rounded-md border-gray-300 shadow-sm text-xs"
                                                    @keydown.enter.prevent="createNewTool"
                                                />
                                                <button
                                                    type="button"
                                                    @click="createNewTool"
                                                    :disabled="createToolLoading"
                                                    class="px-3 py-1.5 bg-indigo-50 hover:bg-indigo-100 border border-indigo-200 text-indigo-700 rounded-md text-xs font-bold transition whitespace-nowrap disabled:opacity-50"
                                                >
                                                    + Add
                                                </button>
                                            </div>
                                        </div>
                                    </div>
                                    <div>
                                        <label class="block text-xs font-bold text-gray-700 uppercase mb-2">Agent Skills (comma-separated)</label>
                                        <input
                                            type="text"
                                            v-model="form.skills"
                                            class="block w-full rounded-md border-gray-300 shadow-sm text-sm"
                                        />
                                    </div>
                                </div>
                                <div class="flex pt-2">
                                    <button type="submit" :disabled="saveLoading" class="w-full px-4 py-2.5 bg-indigo-600 hover:bg-indigo-700 text-white rounded-md text-sm font-bold shadow-sm transition disabled:opacity-50">
                                        {{ saveLoading ? 'Saving...' : 'Save Configuration' }}
                                    </button>
                                </div>
                            </form>
                        </div>
                    </div>

                    <!-- Task history section -->
                    <div class="lg:col-span-2 space-y-6">
                        <div class="bg-white shadow-sm border border-gray-100 rounded-xl p-6">
                            <h3 class="text-lg font-bold text-gray-900 mb-4">Assigned Task History</h3>
                            <div v-if="tasks.length > 0" class="overflow-x-auto">
                                <table class="min-w-full divide-y divide-gray-200">
                                    <thead>
                                        <tr class="bg-gray-50">
                                            <th class="px-6 py-3 text-left text-xs font-bold text-gray-400 uppercase tracking-wider">Task Title</th>
                                            <th class="px-6 py-3 text-left text-xs font-bold text-gray-400 uppercase tracking-wider">Status</th>
                                            <th class="px-6 py-3 text-left text-xs font-bold text-gray-400 uppercase tracking-wider">Retries</th>
                                            <th class="px-6 py-3 text-left text-xs font-bold text-gray-400 uppercase tracking-wider">Date</th>
                                            <th class="px-6 py-3"></th>
                                        </tr>
                                    </thead>
                                    <tbody class="bg-white divide-y divide-gray-100">
                                        <tr v-for="task in tasks" :key="task.id" class="hover:bg-gray-50/50 transition">
                                            <td class="px-6 py-4 whitespace-nowrap">
                                                <div class="text-sm font-bold text-gray-900 truncate max-w-[250px]">{{ task.title }}</div>
                                            </td>
                                            <td class="px-6 py-4 whitespace-nowrap">
                                                <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-bold uppercase" :class="
                                                    task.status === 'passed' ? 'bg-green-100 text-green-800' :
                                                    task.status === 'failed' ? 'bg-red-100 text-red-800' :
                                                    task.status === 'escalated' ? 'bg-rose-100 text-rose-800' :
                                                    task.status === 'in_progress' ? 'bg-blue-100 text-blue-800 animate-pulse' :
                                                    'bg-gray-100 text-gray-800'
                                                ">
                                                    {{ task.status }}
                                                </span>
                                            </td>
                                            <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-600">
                                                {{ task.retry_count }}
                                            </td>
                                            <td class="px-6 py-4 whitespace-nowrap text-xs text-gray-500 font-semibold">
                                                {{ formatDate(task.created_at) }}
                                            </td>
                                            <td class="px-6 py-4 whitespace-nowrap text-right text-sm font-semibold">
                                                <Link :href="`/tasks/${task.id}`" class="text-indigo-600 hover:text-indigo-900">
                                                    View Details
                                                </Link>
                                            </td>
                                        </tr>
                                    </tbody>
                                </table>
                            </div>
                            <div v-else class="text-center py-8 text-sm text-gray-500">
                                No historical tasks assigned to this agent yet.
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </AuthenticatedLayout>
</template>
