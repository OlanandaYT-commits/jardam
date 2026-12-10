import { type FormEvent, useState } from "react";

import { useAuth } from "../auth";

export function LoginPage({ onDone }: { onDone: () => void }) {
  const { login } = useAuth();
  const [phone, setPhone] = useState("");
  const [code, setCode] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    const err = await login(phone.trim(), code.trim());
    setBusy(false);
    if (err) setError(err);
    else onDone();
  };

  return (
    <form className="login card" onSubmit={submit}>
      <h2>Вход</h2>
      <label>
        Телефон или логин
        <input value={phone} onChange={(e) => setPhone(e.target.value)} placeholder="police" autoFocus />
      </label>
      <label>
        Код
        <input value={code} onChange={(e) => setCode(e.target.value)} placeholder={import.meta.env.DEV ? "0000" : ""} inputMode="numeric" />
      </label>
      {error && <p className="error">{error}</p>}
      <button className="primary" disabled={busy || !phone || !code}>
        Войти
      </button>
      {/* На выложенном сайте код свой, подсказка с 0000 только мешала бы */}
      {import.meta.env.DEV && <p className="hint">Демо: citizen, police, fire, ambulance, admin. Код 0000.</p>}
    </form>
  );
}
