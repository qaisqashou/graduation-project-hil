/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        hilBg: '#0F0F13',
        hilCard: '#18181C',
        hilOrange: '#FF5A1F',
        hilGreen: '#22C55E',
        hilText: '#A1A1AA',
      }
    },
  },
  plugins: [],
}