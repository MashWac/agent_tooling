<script setup>
import { ref, computed } from 'vue';
import AuthenticatedLayout from '@/Layouts/AuthenticatedLayout.vue';
import { Head, router } from '@inertiajs/vue3';
import axios from 'axios';

// Wizard step state
const currentStep = ref(1);
const loading = ref(false);
const errorMsg = ref('');

// Step 1: Title
const title = ref('');
// Step 2: Description
const description = ref('');
// Step 3: Directory Path
const directoryPath = ref('');

// Created Topic ID (received after step 3)
const createdTopicId = ref(null);
const createdTopicAgentId = ref(null);

// Step 4: Topic Agent Provider & Model
const agentProvider = ref('openai');
const agentModel = ref('gpt-4o-mini');
const customAgentModel = ref('');

// Step 5: Topic Agent Soul, Identity, Personality
const agentSoul = ref('You are a strategic coordinator. You decompose complex user tasks into clear SMART goals and assign them to specialized sub-agents.');
const agentIdentity = ref('Topic Coordinator');
const agentPersonality = ref('Analytical, methodical, and results-oriented. Demands high quality and detailed test coverage.');

// Step 6: Sub-Agents List
const subAgents = ref([
    {
        name: 'Researcher',
        provider: 'openai',
        model: 'gpt-4o-mini',
        customModel: '',
        soul: 'You are an information gatherer and analyzer. Your job is to extract facts, search code, and answer questions thoroughly.',
        identity: 'Code & Web Researcher',
        personality: 'Curious, detailed, and highly objective.',
        skills: ['code search', 'web search', 'documentation reading'],
        tools: ['web_search', 'grep_search', 'read_file'],
        savedId: null
    },
    {
        name: 'Coder',
        provider: 'openai',
        model: 'gpt-4o-mini',
        customModel: '',
        soul: 'You write high-quality, clean, well-documented code following modern best practices.',
        identity: 'Senior Software Engineer',
        personality: 'Pragmatic, concise, and focused on clean architecture.',
        skills: ['software development', 'refactoring', 'debugging'],
        tools: ['write_file', 'replace_file_content', 'run_command'],
        savedId: null
    }
]);

const newSubAgent = ref({
    name: '',
    provider: 'openai',
    model: 'gpt-4o-mini',
    customModel: ''
});

// Step 7: Sub-agent currently being configured
const activeSubAgentIndex = ref(0);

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

// Available predefined tools for sub-agents
const availableTools = ['web_search', 'read_file', 'write_file', 'replace_file_content', 'run_command', 'grep_search', 'list_dir'];

// Add skill and tool helpers
const tempSkill = ref('');
const tempTool = ref('');

function addSkill(agentIdx) {
    if (tempSkill.value.trim()) {
        subAgents.value[agentIdx].skills.push(tempSkill.value.trim());
        tempSkill.value = '';
    }
}

function removeSkill(agentIdx, skillIdx) {
    subAgents.value[agentIdx].skills.splice(skillIdx, 1);
}

function toggleTool(agentIdx, tool) {
    const idx = subAgents.value[agentIdx].tools.indexOf(tool);
    if (idx === -1) {
        subAgents.value[agentIdx].tools.push(tool);
    } else {
        subAgents.value[agentIdx].tools.splice(idx, 1);
    }
}

function getFinalModel(provider, modelVal, customVal) {
    if (modelVal === 'custom') {
        return customVal || (provider === 'ollama' ? 'llama3' : 'gpt-4o-mini');
    }
    return modelVal;
}

// Validation for current step
const isStepValid = computed(() => {
    if (currentStep.value === 1) return title.value.trim().length > 0;
    if (currentStep.value === 2) return description.value.trim().length > 0;
    if (currentStep.value === 3) return directoryPath.value.trim().length > 0;
    if (currentStep.value === 4) {
        if (agentProvider.value === 'custom') return false;
        if (agentModel.value === 'custom') return customAgentModel.value.trim().length > 0;
        return true;
    }
    if (currentStep.value === 5) {
        return agentSoul.value.trim().length > 0 && agentIdentity.value.trim().length > 0;
    }
    if (currentStep.value === 6) {
        return subAgents.value.length > 0 && subAgents.value.every(sa => sa.name.trim().length > 0);
    }
    if (currentStep.value === 7) {
        return subAgents.value.every(sa => sa.soul.trim().length > 0 && sa.identity.trim().length > 0);
    }
    return false;
});

// Navigation actions
async function nextStep() {
    if (!isStepValid.value) return;
    errorMsg.value = '';
    loading.value = true;

    try {
        if (currentStep.value === 3) {
            // Save Topic
            const res = await axios.post('/api/topics', {
                title: title.value,
                description: description.value,
                directory_path: directoryPath.value
            });
            createdTopicId.value = res.data.id;
        } else if (currentStep.value === 4) {
            // Save Topic Agent
            const modelVal = getFinalModel(agentProvider.value, agentModel.value, customAgentModel.value);
            const res = await axios.post(`/api/topics/${createdTopicId.value}/agent`, {
                provider: agentProvider.value,
                model: modelVal
            });
            createdTopicAgentId.value = res.data.id;
        } else if (currentStep.value === 5) {
            // Update Topic Agent Details
            await axios.put(`/api/topics/${createdTopicId.value}/agent`, {
                soul: agentSoul.value,
                identity: agentIdentity.value,
                personality: agentPersonality.value
            });
        } else if (currentStep.value === 6) {
            // Save each Sub-Agent
            for (let i = 0; i < subAgents.value.length; i++) {
                const sa = subAgents.value[i];
                const modelVal = getFinalModel(sa.provider, sa.model, sa.customModel);
                const res = await axios.post(`/api/topics/${createdTopicId.value}/sub-agents`, {
                    name: sa.name,
                    provider: sa.provider,
                    model: modelVal
                });
                subAgents.value[i].savedId = res.data.id;
            }
        } else if (currentStep.value === 7) {
            // Finalize Sub-agents (update soul, identity, personality, skills, tools)
            for (const sa of subAgents.value) {
                if (sa.savedId) {
                    await axios.put(`/api/sub-agents/${sa.savedId}`, {
                        soul: sa.soul,
                        identity: sa.identity,
                        personality: sa.personality,
                        skills: sa.skills,
                        tools: sa.tools
                    });
                }
            }

            // Redirect to Topic Show Page
            router.visit(`/topics/${createdTopicId.value}`);
            return;
        }

        currentStep.value++;
    } catch (err) {
        console.error(err);
        errorMsg.value = err.response?.data?.message || 'An error occurred while saving. Please try again.';
    } finally {
        loading.value = false;
    }
}

function prevStep() {
    if (currentStep.value > 1) {
        // Can't go back before topic creation once saved to avoid inconsistency
        if (currentStep.value === 4) {
            alert('Topic has already been created. You cannot go back to change the topic details.');
            return;
        }
        currentStep.value--;
    }
}

function addSubAgentToList() {
    if (!newSubAgent.value.name.trim()) return;
    subAgents.value.push({
        name: newSubAgent.value.name,
        provider: newSubAgent.value.provider,
        model: newSubAgent.value.model,
        customModel: newSubAgent.value.customModel,
        soul: `You are a specialist worker focused on ${newSubAgent.value.name.toLowerCase()} tasks.`,
        identity: newSubAgent.value.name,
        personality: 'Focused, precise, and communicative.',
        skills: [newSubAgent.value.name.toLowerCase()],
        tools: ['read_file'],
        savedId: null
    });
    newSubAgent.value = {
        name: '',
        provider: 'openai',
        model: 'gpt-4o-mini',
        customModel: ''
    };
}

function removeSubAgentFromList(index) {
    subAgents.value.splice(index, 1);
}
</script>

<template>
    <Head title="Create Topic Wizard" />

    <AuthenticatedLayout>
        <template #header>
            <h2 class="text-2xl font-bold leading-tight text-gray-800">
                Create New Topic Pipeline
            </h2>
        </template>

        <div class="py-8">
            <div class="mx-auto max-w-4xl sm:px-6 lg:px-8">
                <!-- Progress Tracker -->
                <div class="mb-8 overflow-hidden bg-white/70 backdrop-blur-md shadow-sm border border-white/20 sm:rounded-xl p-6">
                    <nav aria-label="Progress">
                        <ol class="flex flex-wrap items-center justify-between text-xs font-semibold text-gray-500 md:text-sm">
                            <li v-for="step in 7" :key="step" class="flex items-center space-x-2.5" :class="step <= currentStep ? 'text-indigo-600 font-bold' : ''">
                                <span class="flex h-8 w-8 items-center justify-center rounded-full border text-xs" :class="step < currentStep ? 'bg-indigo-600 border-indigo-600 text-white' : step === currentStep ? 'border-indigo-600 text-indigo-600 ring-2 ring-indigo-600/20' : 'border-gray-300 text-gray-400'">
                                    <svg v-if="step < currentStep" class="h-4.5 w-4.5 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="3">
                                        <path stroke-linecap="round" stroke-linejoin="round" d="M5 13l4 4L19 7" />
                                    </svg>
                                    <span v-else>{{ step }}</span>
                                </span>
                                <span class="hidden md:inline">
                                    {{ 
                                        step === 1 ? 'Title' : 
                                        step === 2 ? 'Description' : 
                                        step === 3 ? 'Directory' : 
                                        step === 4 ? 'Agent LLM' : 
                                        step === 5 ? 'Agent Soul' : 
                                        step === 6 ? 'Sub-Agents' : 'Sub-Agent Soul'
                                    }}
                                </span>
                                <svg v-if="step < 7" class="hidden md:block h-5 w-5 text-gray-300" viewBox="0 0 20 20" fill="currentColor">
                                    <path fill-rule="evenodd" d="M7.293 14.707a1 1 0 010-1.414L10.586 10 7.293 6.707a1 1 0 011.414-1.414l4 4a1 1 0 010 1.414l-4 4a1 1 0 01-1.414 0z" clip-rule="evenodd" />
                                </svg>
                            </li>
                        </ol>
                    </nav>
                </div>

                <!-- Form Panel -->
                <div class="overflow-hidden bg-white shadow-xl sm:rounded-xl border border-gray-100 p-8">
                    <!-- Error Message -->
                    <div v-if="errorMsg" class="mb-6 rounded-lg bg-red-50 p-4 border border-red-200 text-sm text-red-600 font-medium flex items-center gap-3">
                        <svg class="h-5 w-5 text-red-500 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
                        </svg>
                        {{ errorMsg }}
                    </div>

                    <!-- STEP 1: Title -->
                    <div v-if="currentStep === 1" class="space-y-6">
                        <div>
                            <h3 class="text-lg font-bold text-gray-900">Step 1: Set Topic Title</h3>
                            <p class="text-sm text-gray-500">Give your autonomous pipeline a clear, descriptive name.</p>
                        </div>
                        <div>
                            <label for="title" class="block text-sm font-semibold text-gray-700">Topic Title</label>
                            <input
                                type="text"
                                id="title"
                                v-model="title"
                                placeholder="e.g., Codebase Documentation Generator, Bug Hunter API"
                                class="mt-2 block w-full rounded-lg border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500"
                                required
                            />
                        </div>
                    </div>

                    <!-- STEP 2: Description -->
                    <div v-if="currentStep === 2" class="space-y-6">
                        <div>
                            <h3 class="text-lg font-bold text-gray-900">Step 2: Describe the Objective</h3>
                            <p class="text-sm text-gray-500">Provide a summary of what tasks this topic pipeline is designed to solve.</p>
                        </div>
                        <div>
                            <label for="description" class="block text-sm font-semibold text-gray-700">Description</label>
                            <textarea
                                id="description"
                                v-model="description"
                                rows="5"
                                placeholder="Describe the pipeline's purpose and general guidelines for execution..."
                                class="mt-2 block w-full rounded-lg border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500"
                                required
                            ></textarea>
                        </div>
                    </div>

                    <!-- STEP 3: Directory Path -->
                    <div v-if="currentStep === 3" class="space-y-6">
                        <div>
                            <h3 class="text-lg font-bold text-gray-900">Step 3: Define Local Directory Path</h3>
                            <p class="text-sm text-gray-500">Where are the files located that the agents will operate on?</p>
                        </div>
                        <div>
                            <label for="directory_path" class="block text-sm font-semibold text-gray-700">Directory Path</label>
                            <input
                                type="text"
                                id="directory_path"
                                v-model="directoryPath"
                                placeholder="e.g., /var/www/html/my-project"
                                class="mt-2 block w-full rounded-lg border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500"
                                required
                            />
                        </div>
                    </div>

                    <!-- STEP 4: Topic Agent Provider & Model -->
                    <div v-if="currentStep === 4" class="space-y-6">
                        <div>
                            <h3 class="text-lg font-bold text-gray-900">Step 4: Configure Topic Coordinator Agent</h3>
                            <p class="text-sm text-gray-500">Select which LLM provider and model will power the Topic Agent.</p>
                        </div>
                        <div class="grid grid-cols-1 gap-6 md:grid-cols-2">
                            <div>
                                <label for="agent_provider" class="block text-sm font-semibold text-gray-700">LLM Provider</label>
                                <select
                                    id="agent_provider"
                                    v-model="agentProvider"
                                    @change="agentModel = modelsByProvider[agentProvider][0].value"
                                    class="mt-2 block w-full rounded-lg border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500"
                                >
                                    <option v-for="prov in providers" :key="prov.value" :value="prov.value">
                                        {{ prov.name }}
                                    </option>
                                </select>
                            </div>
                            <div>
                                <label for="agent_model" class="block text-sm font-semibold text-gray-700">Model</label>
                                <select
                                    id="agent_model"
                                    v-model="agentModel"
                                    class="mt-2 block w-full rounded-lg border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500"
                                >
                                    <option v-for="m in modelsByProvider[agentProvider]" :key="m.value" :value="m.value">
                                        {{ m.name }}
                                    </option>
                                </select>
                            </div>
                        </div>

                        <!-- Custom Model Text Input -->
                        <div v-if="agentModel === 'custom'">
                            <label for="custom_agent_model" class="block text-sm font-semibold text-gray-700">Custom Model Name</label>
                            <input
                                type="text"
                                id="custom_agent_model"
                                v-model="customAgentModel"
                                placeholder="e.g., gpt-4-32k, meta-llama/Llama-3-70b-chat-hf"
                                class="mt-2 block w-full rounded-lg border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500"
                                required
                            />
                        </div>
                    </div>

                    <!-- STEP 5: Topic Agent Setup (Soul, Identity, Personality) -->
                    <div v-if="currentStep === 5" class="space-y-6">
                        <div>
                            <h3 class="text-lg font-bold text-gray-900">Step 5: Define Topic Agent's Persona</h3>
                            <p class="text-sm text-gray-500">Configure the agency, identity, and behavior guidelines for this agent.</p>
                        </div>
                        <div class="space-y-4">
                            <div>
                                <label for="agent_identity" class="block text-sm font-semibold text-gray-700">Agent Identity / Role Name</label>
                                <input
                                    type="text"
                                    id="agent_identity"
                                    v-model="agentIdentity"
                                    class="mt-2 block w-full rounded-lg border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500"
                                    required
                                />
                            </div>
                            <div>
                                <label for="agent_soul" class="block text-sm font-semibold text-gray-700">Soul (Core Directive)</label>
                                <textarea
                                    id="agent_soul"
                                    v-model="agentSoul"
                                    rows="4"
                                    class="mt-2 block w-full rounded-lg border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500"
                                    required
                                ></textarea>
                            </div>
                            <div>
                                <label for="agent_personality" class="block text-sm font-semibold text-gray-700">Personality traits</label>
                                <input
                                    type="text"
                                    id="agent_personality"
                                    v-model="agentPersonality"
                                    class="mt-2 block w-full rounded-lg border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500"
                                />
                            </div>
                        </div>
                    </div>

                    <!-- STEP 6: Create Sub-Agents -->
                    <div v-if="currentStep === 6" class="space-y-6">
                        <div>
                            <h3 class="text-lg font-bold text-gray-900">Step 6: Define Sub-Agents (Workers)</h3>
                            <p class="text-sm text-gray-500">Create the team of specialist agents that will perform the actions.</p>
                        </div>

                        <!-- Current List of Sub-agents -->
                        <div v-if="subAgents.length > 0" class="space-y-3">
                            <div v-for="(sa, idx) in subAgents" :key="idx" class="flex items-center justify-between p-4 bg-gray-50 rounded-xl border border-gray-200">
                                <div>
                                    <span class="font-bold text-gray-900">{{ sa.name }}</span>
                                    <span class="ml-3 text-xs bg-indigo-100 text-indigo-800 px-2.5 py-0.5 rounded-full font-semibold">
                                        {{ sa.provider }} ({{ getFinalModel(sa.provider, sa.model, sa.customModel) }})
                                    </span>
                                </div>
                                <button type="button" @click="removeSubAgentFromList(idx)" class="text-sm font-medium text-red-600 hover:text-red-800">
                                    Remove
                                </button>
                            </div>
                        </div>
                        <div v-else class="text-center py-6 border-2 border-dashed border-gray-300 rounded-xl text-gray-500 text-sm">
                            No sub-agents added. Add at least one specialist to execute tasks.
                        </div>

                        <!-- Add Sub-agent Inline Form -->
                        <div class="p-6 bg-gray-50/50 rounded-xl border border-gray-200/60 space-y-4">
                            <h4 class="font-semibold text-gray-900">Add Specialist Worker</h4>
                            <div class="grid grid-cols-1 gap-4 sm:grid-cols-3">
                                <div>
                                    <label class="block text-xs font-bold text-gray-700 uppercase">Worker Name</label>
                                    <input
                                        type="text"
                                        v-model="newSubAgent.name"
                                        placeholder="e.g., Documenter, QA Tester"
                                        class="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 text-sm"
                                    />
                                </div>
                                <div>
                                    <label class="block text-xs font-bold text-gray-700 uppercase">Provider</label>
                                    <select
                                        v-model="newSubAgent.provider"
                                        @change="newSubAgent.model = modelsByProvider[newSubAgent.provider][0].value"
                                        class="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 text-sm"
                                    >
                                        <option v-for="prov in providers" :key="prov.value" :value="prov.value">
                                            {{ prov.name }}
                                        </option>
                                    </select>
                                </div>
                                <div>
                                    <label class="block text-xs font-bold text-gray-700 uppercase">Model</label>
                                    <select
                                        v-model="newSubAgent.model"
                                        class="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 text-sm"
                                    >
                                        <option v-for="m in modelsByProvider[newSubAgent.provider]" :key="m.value" :value="m.value">
                                            {{ m.name }}
                                        </option>
                                    </select>
                                </div>
                            </div>
                            <div v-if="newSubAgent.model === 'custom'">
                                <label class="block text-xs font-bold text-gray-700 uppercase">Custom Model Name</label>
                                <input
                                    type="text"
                                    v-model="newSubAgent.customModel"
                                    placeholder="e.g. gpt-4o-mini"
                                    class="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 text-sm"
                                />
                            </div>
                            <button
                                type="button"
                                @click="addSubAgentToList"
                                class="inline-flex items-center px-4 py-2 border border-transparent text-sm font-semibold rounded-md shadow-sm text-white bg-indigo-600 hover:bg-indigo-700 focus:outline-none"
                            >
                                Add Worker
                            </button>
                        </div>
                    </div>

                    <!-- STEP 7: Set up each Sub-Agent -->
                    <div v-if="currentStep === 7" class="space-y-6">
                        <div>
                            <h3 class="text-lg font-bold text-gray-900">Step 7: Configure Sub-Agent Personas & Capabilities</h3>
                            <p class="text-sm text-gray-500">Provide the specific directives, skills, and execution tools for each worker agent.</p>
                        </div>

                        <!-- Roster Selector tabs -->
                        <div class="flex border-b border-gray-200">
                            <button
                                v-for="(sa, idx) in subAgents"
                                :key="idx"
                                type="button"
                                @click="activeSubAgentIndex = idx"
                                class="py-2.5 px-4 text-sm font-semibold border-b-2"
                                :class="activeSubAgentIndex === idx ? 'border-indigo-600 text-indigo-600' : 'border-transparent text-gray-500 hover:text-gray-700'"
                            >
                                {{ sa.name }}
                            </button>
                        </div>

                        <!-- Active Sub-agent configuration fields -->
                        <div class="space-y-4 pt-2">
                            <div>
                                <label class="block text-sm font-semibold text-gray-700">Agent Identity</label>
                                <input
                                    type="text"
                                    v-model="subAgents[activeSubAgentIndex].identity"
                                    class="mt-2 block w-full rounded-lg border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500"
                                    required
                                />
                            </div>

                            <div>
                                <label class="block text-sm font-semibold text-gray-700">Soul (Role Mandate)</label>
                                <textarea
                                    v-model="subAgents[activeSubAgentIndex].soul"
                                    rows="4"
                                    class="mt-2 block w-full rounded-lg border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500"
                                    required
                                ></textarea>
                            </div>

                            <div>
                                <label class="block text-sm font-semibold text-gray-700">Personality</label>
                                <input
                                    type="text"
                                    v-model="subAgents[activeSubAgentIndex].personality"
                                    class="mt-2 block w-full rounded-lg border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500"
                                />
                            </div>

                            <!-- Skills Tag Editor -->
                            <div>
                                <label class="block text-sm font-semibold text-gray-700">Skills</label>
                                <div class="mt-2 flex flex-wrap gap-2">
                                    <span v-for="(skill, sidx) in subAgents[activeSubAgentIndex].skills" :key="sidx" class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-gray-100 text-gray-800 border border-gray-200">
                                        {{ skill }}
                                        <button type="button" @click="removeSkill(activeSubAgentIndex, sidx)" class="hover:text-red-600">
                                            &times;
                                        </button>
                                    </span>
                                </div>
                                <div class="mt-2 flex gap-2 max-w-xs">
                                    <input
                                        type="text"
                                        v-model="tempSkill"
                                        placeholder="Add skill..."
                                        class="block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 text-xs"
                                        @keyup.enter="addSkill(activeSubAgentIndex)"
                                    />
                                    <button type="button" @click="addSkill(activeSubAgentIndex)" class="px-3 py-1 bg-gray-800 text-white rounded-md text-xs font-semibold hover:bg-gray-700">
                                        Add
                                    </button>
                                </div>
                            </div>

                            <!-- Tools Selector checkboxes -->
                            <div>
                                <label class="block text-sm font-semibold text-gray-700">Execution Tools</label>
                                <div class="mt-3 grid grid-cols-2 sm:grid-cols-4 gap-3">
                                    <div v-for="tool in availableTools" :key="tool" class="flex items-center">
                                        <input
                                            type="checkbox"
                                            :id="`tool-${tool}`"
                                            :checked="subAgents[activeSubAgentIndex].tools.includes(tool)"
                                            @change="toggleTool(activeSubAgentIndex, tool)"
                                            class="h-4 w-4 rounded border-gray-300 text-indigo-600 focus:ring-indigo-500"
                                        />
                                        <label :for="`tool-${tool}`" class="ml-2 text-xs font-semibold text-gray-700 cursor-pointer">
                                            {{ tool }}
                                        </label>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>

                    <!-- Footer Controls -->
                    <div class="mt-8 flex justify-between border-t border-gray-100 pt-6">
                        <button
                            type="button"
                            @click="prevStep"
                            v-if="currentStep > 1"
                            class="inline-flex items-center px-4 py-2 border border-gray-300 text-sm font-semibold rounded-md text-gray-700 bg-white hover:bg-gray-50 focus:outline-none"
                        >
                            Previous
                        </button>
                        <div v-else></div>

                        <button
                            type="button"
                            @click="nextStep"
                            :disabled="!isStepValid || loading"
                            class="inline-flex items-center px-6 py-2.5 border border-transparent text-sm font-semibold rounded-md shadow-sm text-white bg-indigo-600 hover:bg-indigo-700 focus:outline-none disabled:opacity-50 flex items-center gap-2"
                        >
                            <span v-if="loading">
                                <svg class="animate-spin -ml-1 mr-2 h-4 w-4 text-white" fill="none" viewBox="0 0 24 24">
                                    <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                                    <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                                </svg>
                                Saving...
                            </span>
                            <span v-else>
                                {{ currentStep === 7 ? 'Complete Setup & Launch' : 'Next Step' }}
                            </span>
                        </button>
                    </div>
                </div>
            </div>
        </div>
    </AuthenticatedLayout>
</template>
