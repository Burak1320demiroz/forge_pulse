// https://nuxt.com/docs/api/configuration/nuxt-config
export default defineNuxtConfig({
  compatibilityDate: '2025-07-15',
  ssr: false, // saha cihazında PWA olarak çalışan istemci uygulaması
  devtools: { enabled: false },
  modules: ['@nuxt/ui'],
  css: ['~/assets/css/main.css'],
  colorMode: { preference: 'light', fallback: 'light' },
  icon: { serverBundle: 'local', clientBundle: { scan: true } },
  runtimeConfig: {
    public: { apiBase: 'http://localhost:8000' } // NUXT_PUBLIC_API_BASE ile değişir
  },
  app: {
    head: {
      htmlAttrs: { lang: 'tr' },
      title: 'ForgePulse · Duruş tahmini',
      meta: [
        { name: 'viewport', content: 'width=device-width, initial-scale=1, viewport-fit=cover' },
        { name: 'theme-color', content: '#ffffff' },
        { name: 'description', content: 'Makine bazlı 8 saatlik plansız duruş riski, nedenleri ve bakım onayı' }
      ]
    }
  }
})
