<script setup lang="ts">
import { ref } from 'vue';
import Menubar from '@cjdevstudios/bumblevue/menubar';
import type { Edge, Node } from '@xyflow/vue';
import { shallowRef } from 'vue';
import { Background, Controls, MiniMap, VueFlow } from '@xyflow/vue';

import '@xyflow/vue/dist/style.css';

import { useRouter } from 'vue-router';

const router = useRouter();

const items = ref([
    {
        label: 'Accueil',
        command: () => {
            router.push('/');
        }
    },
    {
        label: 'Login',
        command: () => {
            router.push('/login');
        }
    }
]);
 
const nodes = shallowRef<Node[]>([
  { id: '1', position: { x: 0, y: 0 }, data: { label: 'Hello' } },
  { id: '2', position: { x: 300, y: 0 }, data: { label: 'World' } },
]);
 
const edges = shallowRef<Edge[]>([{ id: '1->2', source: '1', target: '2', type: 'smoothstep' }]);
</script>

<template>
    <Menubar :model="items">
        <template #item="{ item, props }">
            <a class="flex items-center" v-bind="props.action">
                <span>{{ item.label }}</span>
            </a>
        </template>
    </Menubar>
    <div style="width: 100vw; height: 100vh;">
    <VueFlow :nodes="nodes" :edges="edges">
      <Background variant="dots" :gap="12" :size="1" />
    </VueFlow>
  </div>
</template>
