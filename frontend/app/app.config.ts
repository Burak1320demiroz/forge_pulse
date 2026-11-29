export default defineAppConfig({
  ui: {
    colors: {
      primary: 'neutral',
      neutral: 'neutral',
      success: 'green',
      warning: 'orange',
      error: 'red'
    },
    button: {
      // Saha: eldivenle kullanım için her dokunma hedefi en az 48 px (Slayt 11)
      slots: { base: 'font-semibold min-h-12 min-w-12 justify-center' }
    }
  }
})
