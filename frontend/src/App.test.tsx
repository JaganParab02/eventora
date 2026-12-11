import { render, screen } from '@testing-library/react'
import { expect, it } from 'vitest'
import App from './App'

it('identifies the Eventora application with a page heading', () => {
  render(<App />)
  expect(screen.getByRole('heading', { level: 1, name: 'Eventora' })).toBeDefined()
})
