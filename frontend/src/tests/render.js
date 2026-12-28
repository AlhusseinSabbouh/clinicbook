import { createApp, h } from 'vue'

/** Let pending promises and the DOM updates they cause finish. */
export const settle = () => new Promise((resolve) => setTimeout(resolve))

/** Mount a component without a router and return its root element. */
export async function render(component, props = {}) {
  const root = document.createElement('div')
  const app = createApp({ render: () => h(component, props) })
  app.component('RouterLink', { render() { return h('a', this.$slots.default?.()) } })
  app.mount(root)
  await settle()
  return root
}
