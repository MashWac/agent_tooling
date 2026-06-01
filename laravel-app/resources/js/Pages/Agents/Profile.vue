<script setup>
import AuthenticatedLayout from '@/Layouts/AuthenticatedLayout.vue';
import { Head, Link } from '@inertiajs/vue3';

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
    }
});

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
                    <!-- Persona configuration card -->
                    <div class="lg:col-span-1 space-y-6">
                        <div class="bg-white shadow-sm border border-gray-100 rounded-xl p-6 space-y-5">
                            <h3 class="text-lg font-bold text-gray-900">Agent Persona</h3>
                            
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
