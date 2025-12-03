/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{vue,js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        primary: {
          DEFAULT: '#0052cc',
          hover: '#0047b3',
          light: 'rgba(0, 82, 204, 0.1)'
        },
        success: '#36b37e',
        error: '#ff5630',
        warning: '#ff9800'
      },
      boxShadow: {
        'panel': '0 4px 12px rgba(0,0,0,0.15)',
        'hover': '0 6px 16px rgba(0,0,0,0.2)'
      },
      backdropBlur: {
        'panel': '10px'
      }
    },
  },
  plugins: [],
}
