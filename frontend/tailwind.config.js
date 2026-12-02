/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        background: '#0B0F17',
        surface: {
          DEFAULT: '#111827',
          elevated: '#161F30',
          hover: '#1B263B',
        },
        border: {
          subtle: '#1E293B',
          accent: '#2E3F5B',
        },
        predictor: {
          perceptron: '#38BDF8',
          adaptive: '#F59E0B',
          hysteresis: '#10B981',
          meta: '#E879F9',
          fsm: '#818CF8',
        },
        status: {
          taken: '#10B981',
          notTaken: '#F43F5E',
        }
      },
      fontFamily: {
        mono: ['ui-monospace', 'SFMono-Regular', 'Menlo', 'Monaco', 'Consolas', '"Liberation Mono"', '"Courier New"', 'monospace'],
        sans: ['Inter', 'system-ui', '-apple-system', 'BlinkMacSystemFont', 'Segoe UI', 'Roboto', 'sans-serif'],
      }
    },
  },
  plugins: [],
}
