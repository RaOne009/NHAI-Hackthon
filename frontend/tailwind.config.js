/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        nhai: {
          blue: '#003087',
          'blue-light': '#0051B5',
          orange: '#FA7D14',
          'orange-light': '#FFA040',
          gray: '#F4F6FA',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
      },
    },
  },
  plugins: [],
}
