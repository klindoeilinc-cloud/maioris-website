const SOURCES = ["contact", "diagnostic", "partners", "subscribe"];
const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const json = (body, status) =>
  new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json" } });

export async function onRequestPost({ request, env }) {
  let b;
  try { b = await request.json(); } catch { return json({ ok: false }, 400); }

  if (b.website) return json({ ok: true }, 200);            // piège anti-robots : champ caché rempli
  if (!SOURCES.includes(b.source)) return json({ ok: false }, 400);
  const email = String(b.email ?? "").trim().toLowerCase().slice(0, 254);
  if (!EMAIL.test(email)) return json({ ok: false, error: "email" }, 400);

  // Liste blanche : l'app refuse tout champ inconnu au premier niveau.
  const body = {
    source: b.source,
    external_id: crypto.randomUUID(),                        // même identifiant à chaque nouvel essai
    lang: b.lang === "en" ? "en" : "fr",
    name: String(b.name ?? "").trim().slice(0, 200),
    email,
    ...(b.org ? { org: String(b.org).slice(0, 200) } : {}),
    ...(b.message ? { message: String(b.message).slice(0, 5000) } : {}),
    ...(b.payload && typeof b.payload === "object" ? { payload: b.payload } : {}),
  };

  for (let i = 0; i < 3; i++) {
    try {
      const r = await fetch("https://app.maioris.net/api/ingest", {
        method: "POST",
        headers: {
          "content-type": "application/json",
          "CF-Access-Client-Id": env.APP_ACCESS_CLIENT_ID,
          "CF-Access-Client-Secret": env.APP_ACCESS_CLIENT_SECRET,
        },
        body: JSON.stringify(body),
      });
      if (r.status === 200 || r.status === 201) return json({ ok: true }, 200);
      if (r.status < 500) return json({ ok: false }, 502);   // refus définitif : inutile de réessayer
    } catch { /* réseau : on réessaie */ }
  }
  return json({ ok: false }, 502);
}
