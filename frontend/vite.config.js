import { defineConfig } from 'vite';
import vue from '@vitejs/plugin-vue';
export default defineConfig({
    plugins: [vue()],
    server: {
        host: '127.0.0.1',
        port: 5173
    },
    build: {
        rollupOptions: {
            output: {
                manualChunks: {
                    'vendor-vue': ['vue', 'pinia', 'vue-router'],
                    'vendor-element-plus': ['element-plus'],
                    'vendor-echarts': ['echarts'],
                },
            },
        },
    },
});
