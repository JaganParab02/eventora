import {fireEvent,screen,waitFor} from '@testing-library/react'
import {expect,it} from 'vitest'
import {setup,signIn,resetAfterTest} from './testSupport'
resetAfterTest()
it('requires login, restores a permitted route, and logs out',async()=>{
  setup('/admin')
  await signIn()
  await waitFor(()=>expect(location.pathname).toBe('/events'))
  fireEvent.click(screen.getByRole('button',{name:'Sign out'}))
  await waitFor(()=>expect(location.pathname).toBe('/login'))
})
it('shows registration errors without accepting a role',async()=>{
  setup('/register','user',()=>Response.json({detail:'Email already registered'},{status:409}))
  fireEvent.change(await screen.findByLabelText('Name'),{target:{value:'Alex'}})
  fireEvent.change(screen.getByLabelText('Email'),{target:{value:'alex@example.org'}})
  fireEvent.change(screen.getByLabelText('Password'),{target:{value:'long-enough-secret'}})
  fireEvent.click(screen.getByRole('button',{name:'Create account'}))
  expect(await screen.findByRole('alert')).toHaveProperty('textContent','Email already registered')
  expect(screen.queryByLabelText('Role')).toBeNull()
})
