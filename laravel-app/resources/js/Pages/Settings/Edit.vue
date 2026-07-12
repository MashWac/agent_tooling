<script setup>
import AuthenticatedLayout from '@/Layouts/AuthenticatedLayout.vue';
import { Head, useForm } from '@inertiajs/vue3';
import { ref } from 'vue';

const props = defineProps({
    keys: {
        type: Object,
        required: true
    }
});

const form = useForm({
    nvidia_api_key: props.keys.nvidia_api_key || '',
    anthropic_api_key: props.keys.anthropic_api_key || '',
    openai_api_key: props.keys.openai_api_key || '',
    gemini_api_key: props.keys.gemini_api_key || '',
});

const showSuccess = ref(false);

function submit() {
    form.post(route('settings.update'), {
        onSuccess: () => {
            showSuccess.value = true;
            setTimeout(() => {
                showSuccess.value = false;
            }, 3000);
        }
    });
}
</script>

<template>
    <Head title="API Provider Settings" />

    <AuthenticatedLayout>
        <template #header>
            <h2 class="text-2xl font-bold leading-tight text-gray-800">
                API Provider Settings
            </h2>
        </template>

        <div class="py-12">
            <div class="mx-auto max-w-3xl sm:px-6 lg:px-8">
                <div class="overflow-hidden bg-white shadow-sm border border-gray-100 sm:rounded-xl p-8">
                    
                    <div class="mb-6">
                        <h3 class="text-lg font-bold text-gray-900">Configure LLM Provider Credentials</h3>
                        <p class="text-sm text-gray-500 mt-1">
                            These credentials are dynamically shared between the Laravel coordinator and the python-agents runtime. Updating them will immediately take effect on the next thought or action step.
                        </p>
                    </div>

                    <!-- Notification -->
                    <div v-if="showSuccess" class="mb-6 p-4 bg-green-50 border border-green-200 text-sm text-green-700 rounded-lg font-semibold flex items-center gap-2">
                        <svg class="h-5 w-5 text-green-500" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                        </svg>
                        API keys and environment files updated successfully!
                    </div>

                    <form @submit.prevent="submit" class="space-y-6">
                        <!-- NVIDIA API Key -->
                        <div class="space-y-2">
                            <label for="nvidia" class="block text-xs font-bold text-gray-700 uppercase tracking-wider">
                                NVIDIA NIM API Key
                            </label>
                            <input
                                id="nvidia"
                                type="password"
                                v-model="form.nvidia_api_key"
                                placeholder="Enter NVIDIA API key (e.g. nvapi-...)"
                                class="mt-1 block w-full rounded-lg border-gray-300 shadow-sm text-sm focus:border-indigo-500 focus:ring-indigo-500 font-mono"
                            />
                            <p class="text-xs text-gray-400">
                                Required to use Nvidia host models such as DeepSeek V4 Flash (integrate.api.nvidia.com).
                            </p>
                        </div>

                        <!-- Anthropic Claude API Key -->
                        <div class="space-y-2">
                            <label for="anthropic" class="block text-xs font-bold text-gray-700 uppercase tracking-wider">
                                Anthropic Claude API Key
                            </label>
                            <input
                                id="anthropic"
                                type="password"
                                v-model="form.anthropic_api_key"
                                placeholder="Enter Anthropic API key (e.g. sk-ant-...)"
                                class="mt-1 block w-full rounded-lg border-gray-300 shadow-sm text-sm focus:border-indigo-500 focus:ring-indigo-500 font-mono"
                            />
                            <p class="text-xs text-gray-400">
                                Required for Anthropic Claude provider models.
                            </p>
                        </div>

                        <!-- OpenAI API Key -->
                        <div class="space-y-2">
                            <label for="openai" class="block text-xs font-bold text-gray-700 uppercase tracking-wider">
                                OpenAI API Key
                            </label>
                            <input
                                id="openai"
                                type="password"
                                v-model="form.openai_api_key"
                                placeholder="Enter OpenAI API key (e.g. sk-proj-...)"
                                class="mt-1 block w-full rounded-lg border-gray-300 shadow-sm text-sm focus:border-indigo-500 focus:ring-indigo-500 font-mono"
                            />
                            <p class="text-xs text-gray-400">
                                Required for OpenAI cloud models (GPT-4o, GPT-4o-mini).
                            </p>
                        </div>

                        <!-- Google Gemini API Key -->
                        <div class="space-y-2">
                            <label for="gemini" class="block text-xs font-bold text-gray-700 uppercase tracking-wider">
                                Google Gemini API Key
                            </label>
                            <input
                                id="gemini"
                                type="password"
                                v-model="form.gemini_api_key"
                                placeholder="Enter Gemini API key"
                                class="mt-1 block w-full rounded-lg border-gray-300 shadow-sm text-sm focus:border-indigo-500 focus:ring-indigo-500 font-mono"
                            />
                            <p class="text-xs text-gray-400">
                                Required for Google Gemini models (gemini-1.5-pro, gemini-1.5-flash).
                            </p>
                        </div>

                        <div class="pt-4 border-t border-gray-150 flex items-center justify-end gap-3">
                            <button
                                type="submit"
                                :disabled="form.processing"
                                class="inline-flex items-center px-6 py-2.5 bg-indigo-600 hover:bg-indigo-700 text-white rounded-lg text-sm font-bold shadow-sm transition disabled:opacity-50"
                            >
                                {{ form.processing ? 'Saving Changes...' : 'Save Settings' }}
                            </button>
                        </div>
                    </form>
                </div>
            </div>
        </div>
    </AuthenticatedLayout>
</template>
