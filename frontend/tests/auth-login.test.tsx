import { screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it } from 'vitest';
import { exercisesPayload, mockFetchJson, renderAt } from './utils';

const EMAIL = 'demo@rehaverse.local';
const PASSWORD = 'demo1234';

beforeEach(() => {
  window.localStorage.clear();
  window.sessionStorage.clear();
});

describe('login', () => {
  it('sends signed-out visitors to the login page', async () => {
    renderAt('/exercises', { signedIn: false });
    expect(await screen.findByRole('heading', { level: 1, name: 'Sign in' })).toBeInTheDocument();
    expect(screen.queryByRole('navigation', { name: 'Main' })).not.toBeInTheDocument();
  });

  it('rejects empty and wrong credentials without revealing which field was wrong', async () => {
    renderAt('/login', { signedIn: false });
    await userEvent.click(screen.getByRole('button', { name: 'Sign in' }));
    expect(await screen.findByText('Enter your email.')).toBeInTheDocument();
    expect(screen.getByText('Enter your password.')).toBeInTheDocument();

    await userEvent.type(screen.getByLabelText('Email'), EMAIL);
    await userEvent.type(screen.getByLabelText('Password'), 'wrong-password');
    await userEvent.click(screen.getByRole('button', { name: 'Sign in' }));
    expect(await screen.findByText('Email or password is incorrect.')).toBeInTheDocument();
  });

  it('signs the demo account in and opens the app', async () => {
    mockFetchJson(exercisesPayload);
    renderAt('/login', { signedIn: false });
    await userEvent.type(screen.getByLabelText('Email'), EMAIL);
    await userEvent.type(screen.getByLabelText('Password'), PASSWORD);
    await userEvent.click(screen.getByRole('button', { name: 'Sign in' }));
    expect(
      await screen.findByRole('heading', { level: 1, name: /understand your movement/i }),
    ).toBeInTheDocument();
  });

  it('shows and hides the password with the eye button', async () => {
    renderAt('/login', { signedIn: false });
    const field = screen.getByLabelText('Password');
    expect(field).toHaveAttribute('type', 'password');
    await userEvent.click(screen.getByRole('button', { name: 'Show password' }));
    expect(field).toHaveAttribute('type', 'text');
    await userEvent.click(screen.getByRole('button', { name: 'Hide password' }));
    expect(field).toHaveAttribute('type', 'password');
  });
});

describe('create account', () => {
  it('validates the form, shows the strength hint only while typing, and sends the user back to sign in', async () => {
    renderAt('/login', { signedIn: false });
    await userEvent.click(screen.getByRole('button', { name: 'Create account' }));
    expect(await screen.findByRole('heading', { level: 1, name: 'Create account' })).toBeInTheDocument();
    expect(screen.queryByText(/password$/i, { selector: 'p' })).not.toBeInTheDocument();

    await userEvent.click(screen.getByRole('button', { name: 'Create account' }));
    expect(await screen.findByText('Enter a display name.')).toBeInTheDocument();
    expect(screen.getByText('Please confirm to continue.')).toBeInTheDocument();

    await userEvent.type(screen.getByLabelText('Display name'), 'Alex');
    await userEvent.type(screen.getByLabelText('Email'), 'alex@example.com');
    await userEvent.type(screen.getByLabelText('Password'), 'Passw0rd!x');
    expect(screen.getByText('Strong password')).toBeInTheDocument();
    await userEvent.type(screen.getByLabelText('Confirm password'), 'Passw0rd!x');
    await userEvent.click(screen.getByRole('checkbox'));
    await userEvent.click(screen.getByRole('button', { name: 'Create account' }));

    expect(await screen.findByRole('heading', { level: 1, name: 'Sign in' })).toBeInTheDocument();
    expect(screen.getByLabelText('Email')).toHaveValue('alex@example.com');
    expect(screen.getByRole('status')).toHaveTextContent(/not connected yet/i);
  });
});

describe('account menu', () => {
  it('opens from the avatar, offers Settings and Sign out, and signs out', async () => {
    mockFetchJson(exercisesPayload);
    renderAt('/');
    const trigger = screen.getByRole('button', { name: /account menu for demo user/i });
    await userEvent.click(trigger);
    const menu = await screen.findByRole('menu', { name: 'Account' });
    expect(within(menu).getByRole('menuitem', { name: 'Settings' })).toBeInTheDocument();
    await userEvent.click(within(menu).getByRole('menuitem', { name: 'Sign out' }));
    expect(await screen.findByRole('heading', { level: 1, name: 'Sign in' })).toBeInTheDocument();
  });
});
