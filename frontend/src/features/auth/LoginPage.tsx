import { Eye, EyeOff } from 'lucide-react';
import { useState, type CSSProperties, type FormEvent } from 'react';
import { Navigate, useLocation, useNavigate } from 'react-router-dom';
import { ApiError } from '../../shared/services/apiClient';
import { BrandMark } from '../../shared/components';
import { cx } from '../../shared/utils/cx';
import { homePathFor } from '../../app/routes/navigation';
import { useAuth } from './useAuth';
import { useTypewriter } from './useTypewriter';
import './LoginPage.css';

type Mode = 'sign-in' | 'create';

const HEADLINE = ['Move with confidence.', 'Review with care.'] as const;
const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

function passwordScore(value: string): number {
  if (!value) return 0;
  let score = 0;
  if (value.length >= 8) score += 1;
  if (/[a-z]/.test(value) && /[A-Z]/.test(value)) score += 1;
  if (/\d/.test(value)) score += 1;
  if (/[^A-Za-z0-9]/.test(value) || value.length >= 12) score += 1;
  return Math.max(1, score);
}

const SCORE_LABEL = ['', 'Weak password', 'Fair password', 'Good password', 'Strong password'];

interface PasswordFieldProps {
  id: string;
  label: string;
  value: string;
  onChange: (value: string) => void;
  autoComplete: string;
  placeholder: string;
  error?: string;
  toggle?: boolean;
}

function PasswordField({
  id,
  label,
  value,
  onChange,
  autoComplete,
  placeholder,
  error,
  toggle = true,
}: PasswordFieldProps) {
  const [visible, setVisible] = useState(false);
  const errorId = `${id}-error`;
  return (
    <div className="rv-login__field">
      <label htmlFor={id}>{label}</label>
      <div className={cx('rv-login__input', error && 'rv-login__input--bad')}>
        <input
          id={id}
          type={visible ? 'text' : 'password'}
          value={value}
          autoComplete={autoComplete}
          placeholder={placeholder}
          aria-invalid={error ? true : undefined}
          aria-describedby={error ? errorId : undefined}
          onChange={(event) => onChange(event.target.value)}
        />
        {toggle && (
          <button
            type="button"
            className="rv-login__eye"
            aria-label={visible ? 'Hide password' : 'Show password'}
            aria-pressed={visible}
            onClick={() => setVisible((v) => !v)}
          >
            {visible ? <EyeOff aria-hidden="true" /> : <Eye aria-hidden="true" />}
          </button>
        )}
      </div>
      {error && (
        <p id={errorId} className="rv-login__error" role="alert">
          {error}
        </p>
      )}
    </div>
  );
}

interface TextFieldProps {
  id: string;
  label: string;
  value: string;
  onChange: (value: string) => void;
  autoComplete: string;
  placeholder: string;
  type?: string;
  error?: string;
  maxLength?: number;
}

function TextField({
  id,
  label,
  value,
  onChange,
  autoComplete,
  placeholder,
  type = 'text',
  error,
  maxLength,
}: TextFieldProps) {
  const errorId = `${id}-error`;
  return (
    <div className="rv-login__field">
      <label htmlFor={id}>{label}</label>
      <div className={cx('rv-login__input', error && 'rv-login__input--bad')}>
        <input
          id={id}
          type={type}
          value={value}
          autoComplete={autoComplete}
          placeholder={placeholder}
          maxLength={maxLength}
          aria-invalid={error ? true : undefined}
          aria-describedby={error ? errorId : undefined}
          onChange={(event) => onChange(event.target.value)}
        />
      </div>
      {error && (
        <p id={errorId} className="rv-login__error" role="alert">
          {error}
        </p>
      )}
    </div>
  );
}

function SignInForm({
  onSwitch,
  notice,
  initialEmail,
}: {
  onSwitch: () => void;
  notice: string | null;
  initialEmail: string;
}) {
  const { signIn, logoutError, retryLogout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [email, setEmail] = useState(initialEmail);
  const [password, setPassword] = useState('');
  const [errors, setErrors] = useState<{ email?: string; password?: string }>({});
  const [failed, setFailed] = useState(false);
  const [unreachable, setUnreachable] = useState(false);
  const [serverError, setServerError] = useState<ApiError | null>(null);
  const [busy, setBusy] = useState(false);
  const [showReset, setShowReset] = useState(false);

  const from = (location.state as { from?: string } | null)?.from;

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (busy) return;
    const next: typeof errors = {};
    if (!email.trim()) next.email = 'Enter your email.';
    else if (!EMAIL_PATTERN.test(email.trim())) next.email = 'Enter a valid email address.';
    if (!password) next.password = 'Enter your password.';
    setErrors(next);
    setFailed(false);
    setUnreachable(false);
    setServerError(null);
    if (next.email || next.password) return;

    setBusy(true);
    try {
      const account = await signIn(email, password);
      if (account) navigate(from ?? homePathFor(account.role), { replace: true });
      else setFailed(true);
    } catch (error) {
      if (error instanceof ApiError && !error.isNetworkError) setServerError(error);
      else setUnreachable(true);
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <p className="rv-login__eyebrow">Welcome back</p>
      <h1 className="rv-login__title">Sign in</h1>
      <p className="rv-login__sub">Welcome back. Enter your details to continue.</p>
      <form className="rv-login__form" onSubmit={submit} noValidate aria-label="Sign in">
        {notice && !failed && !unreachable && !serverError && (
          <p className="rv-login__banner rv-login__banner--info" role="status">
            {notice}
          </p>
        )}
        {failed && (
          <p className="rv-login__banner rv-login__banner--bad" role="alert">
            Email or password is incorrect.
          </p>
        )}
        {logoutError && (
          <div className="rv-login__banner rv-login__banner--bad" role="alert">
            <p>
              You are signed out on this device, but the server could not end your session, so it may still be
              active. Try signing out again.
              {logoutError.requestId && <> (reference {logoutError.requestId})</>}
            </p>
            <button
              type="button"
              className="rv-login__link"
              disabled={busy}
              onClick={() => void retryLogout()}
            >
              Retry sign-out
            </button>
          </div>
        )}
        {serverError && (
          <p className="rv-login__banner rv-login__banner--bad" role="alert">
            The RehaVerse service returned an error (HTTP {serverError.status}). {serverError.message} Try
            again, and quote reference {serverError.requestId ?? 'none'} if it keeps happening.
          </p>
        )}
        {unreachable && (
          <p className="rv-login__banner rv-login__banner--bad" role="alert">
            The RehaVerse service could not be reached. Check that it is running and try again.
          </p>
        )}
        <TextField
          id="signin-email"
          label="Email"
          type="email"
          value={email}
          onChange={setEmail}
          autoComplete="username"
          placeholder="you@example.com"
          error={errors.email}
        />
        <PasswordField
          id="signin-password"
          label="Password"
          value={password}
          onChange={setPassword}
          autoComplete="current-password"
          placeholder="Enter your password"
          error={errors.password}
        />
        <div className="rv-login__row">
          <button
            type="button"
            className="rv-login__link"
            onClick={() => setShowReset((v) => !v)}
            aria-expanded={showReset}
          >
            Forgot password?
          </button>
        </div>
        {showReset && (
          <p className="rv-login__note" role="status">
            Password reset is handled by your team admin. Ask them to send you a reset.
          </p>
        )}
        <button type="submit" className="rv-login__primary" disabled={busy}>
          {busy ? 'Signing in…' : 'Sign in'}
        </button>
      </form>
      <div className="rv-login__or">
        <span>New to RehaVerse?</span>
      </div>
      <button type="button" className="rv-login__secondary" onClick={onSwitch}>
        Create account
      </button>
    </>
  );
}

function CreateAccountForm({
  onSwitch,
  onCreated,
}: {
  onSwitch: () => void;
  onCreated: (email: string) => void;
}) {
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirm, setConfirm] = useState('');
  const [agreed, setAgreed] = useState(false);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const score = passwordScore(password);

  function submit(event: FormEvent) {
    event.preventDefault();
    const next: Record<string, string> = {};
    if (!name.trim()) next.name = 'Enter a display name.';
    if (!email.trim()) next.email = 'Enter your email.';
    else if (!EMAIL_PATTERN.test(email.trim())) next.email = 'Enter a valid email address.';
    if (password.length < 8 || !/\d/.test(password) || !/[A-Za-z]/.test(password)) {
      next.password = 'Use at least 8 characters, with letters and numbers.';
    }
    if (!confirm || confirm !== password) next.confirm = 'Passwords do not match.';
    if (!agreed) next.agreed = 'Please confirm to continue.';
    setErrors(next);
    if (Object.keys(next).length > 0) return;
    // Sign-up is not connected to the backend: accounts are provisioned by the team, nothing is stored.
    onCreated(email.trim());
  }

  return (
    <>
      <p className="rv-login__eyebrow">Get started</p>
      <h1 className="rv-login__title">Create account</h1>
      <p className="rv-login__sub">Set up your trainee account in a minute.</p>
      <form
        className="rv-login__form rv-login__form--create"
        onSubmit={submit}
        noValidate
        aria-label="Create account"
      >
        <TextField
          id="create-name"
          label="Display name"
          value={name}
          onChange={setName}
          autoComplete="nickname"
          placeholder="Your name"
          maxLength={40}
          error={errors.name}
        />
        <TextField
          id="create-email"
          label="Email"
          type="email"
          value={email}
          onChange={setEmail}
          autoComplete="email"
          placeholder="you@example.com"
          error={errors.email}
        />
        <PasswordField
          id="create-password"
          label="Password"
          value={password}
          onChange={setPassword}
          autoComplete="new-password"
          placeholder="8+ characters"
          error={errors.password}
        />
        {password && (
          <div className="rv-login__strength" data-score={score}>
            <div className="rv-login__meter" aria-hidden="true">
              <i />
              <i />
              <i />
              <i />
            </div>
            <p>{SCORE_LABEL[score]}</p>
          </div>
        )}
        <PasswordField
          id="create-confirm"
          label="Confirm password"
          value={confirm}
          onChange={setConfirm}
          autoComplete="new-password"
          placeholder="Re-enter password"
          error={errors.confirm}
          toggle={false}
        />
        <label className="rv-login__check rv-login__check--agree">
          <input type="checkbox" checked={agreed} onChange={(event) => setAgreed(event.target.checked)} />
          <span>
            I&rsquo;m 18 or older and agree to the <a href="#terms">Terms</a> and&nbsp;
            <a href="#privacy">Privacy&nbsp;Notice</a>.
          </span>
        </label>
        {errors.agreed && (
          <p className="rv-login__error" role="alert">
            {errors.agreed}
          </p>
        )}
        <button type="submit" className="rv-login__primary">
          Create account
        </button>
      </form>
      <p className="rv-login__swap">
        Already have an account?{' '}
        <button type="button" className="rv-login__link" onClick={onSwitch}>
          Sign in
        </button>
      </p>
    </>
  );
}

export function LoginPage() {
  const { user } = useAuth();
  const [mode, setMode] = useState<Mode>('sign-in');
  const [notice, setNotice] = useState<string | null>(null);
  const [prefillEmail, setPrefillEmail] = useState('');
  const { typed, active } = useTypewriter(HEADLINE);

  if (user) return <Navigate to={homePathFor(user.role)} replace />;

  const photo = `url(${import.meta.env.BASE_URL}login-photo.jpg)`;

  return (
    <main className="rv-login" style={{ '--rv-login-photo': photo } as CSSProperties}>
      <section className="rv-login__hero" aria-label="RehaVerse">
        <div className="rv-login__brand">
          <BrandMark size={40} />
          <span>RehaVerse</span>
        </div>
        <div className="rv-login__caption">
          <h2 aria-label={HEADLINE.join(' ')}>
            {HEADLINE.map((line, index) => (
              <span
                key={line}
                aria-hidden="true"
                className={cx(
                  'rv-login__line',
                  index === 1 && 'rv-login__line--accent',
                  active === index && 'rv-login__line--typing',
                )}
              >
                {typed[index]}
              </span>
            ))}
          </h2>
          <p>Compare your exercise with an approved reference and share the result with your supervisor.</p>
        </div>
      </section>
      <section className="rv-login__panel">
        <div className="rv-login__box">
          <div className="rv-login__mobile-brand">
            <BrandMark size={36} />
            <span>RehaVerse</span>
          </div>
          {mode === 'sign-in' ? (
            <SignInForm
              key="sign-in"
              notice={notice}
              initialEmail={prefillEmail}
              onSwitch={() => {
                setNotice(null);
                setMode('create');
              }}
            />
          ) : (
            <CreateAccountForm
              key="create"
              onSwitch={() => setMode('sign-in')}
              onCreated={(email) => {
                setPrefillEmail(email);
                setNotice(
                  'Self sign-up is not available yet. Accounts are provisioned by your supervisor, so sign in with the login you were given.',
                );
                setMode('sign-in');
              }}
            />
          )}
        </div>
      </section>
    </main>
  );
}
