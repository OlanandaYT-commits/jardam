import { type FormEvent, useState } from "react";

import { useAuth } from "../auth";

export function LoginPage({ onDone }: { onDone: () => void }) {
  const { login, register } = useAuth();
  const [isNew, setIsNew] = useState(false);
  const [phone, setPhone] = useState("");
  const [name, setName] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    const err = isNew
      ? await register(phone.trim(), password, name.trim())
      : await login(phone.trim(), password);
    setBusy(false);
    if (err) setError(err);
    else onDone();
  };

  const switchMode = () => {
    setIsNew(!isNew);
    setPassword("");
    setError(null);
  };

  return (
    <div className="auth">
      <form className="login" onSubmit={submit}>
        <h1>{isNew ? "Регистрация жителя" : "Вход"}</h1>
        <label>
          {isNew ? "Телефон" : "Телефон или логин"}
          <input
            value={phone}
            onChange={(e) => setPhone(e.target.value)}
            placeholder={isNew ? "+996 700 123 456" : ""}
            autoComplete="username"
            autoFocus
          />
        </label>
        {isNew && (
          <label>
            Имя (необязательно)
            <input value={name} onChange={(e) => setName(e.target.value)} autoComplete="name" />
          </label>
        )}
        <label>
          Пароль
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            autoComplete={isNew ? "new-password" : "current-password"}
          />
        </label>
        {isNew && <p className="hint">Не короче 8 символов и не только цифры.</p>}
        {error && <p className="error">{error}</p>}
        <button className="primary" disabled={busy || !phone || !password}>
          {isNew ? "Зарегистрироваться" : "Войти"}
        </button>
        <button type="button" className="link" onClick={switchMode} disabled={busy}>
          {isNew ? "У меня уже есть аккаунт" : "Первый раз? Регистрация"}
        </button>
        <p className="hint">Аккаунты служб выдаёт администратор.</p>
        {/* На выложенном сайте код свой, подсказка с 0000 только мешала бы */}
        {import.meta.env.DEV && <p className="hint">Демо: citizen, police, fire, ambulance, admin. Пароль 0000.</p>}
      </form>
    </div>
  );
}
