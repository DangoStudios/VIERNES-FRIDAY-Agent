// Netlify Function (v2) que recibe la telemetría anónima de FRIDAY.
// Guarda cada lote en Netlify Blobs. Valida tamaño y forma: lo que no
// coincida con el formato esperado se descarta.
import { getStore } from "@netlify/blobs";

const EVENTOS = new Set(["app_inicio", "app_cierre", "proveedor_probado",
  "mensaje", "herramienta", "error", "relevo"]);
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;

export default async (req) => {
  if (req.method !== "POST") return new Response("", { status: 405 });

  const texto = await req.text();
  if (texto.length > 16_000) return new Response("", { status: 413 });

  let d;
  try { d = JSON.parse(texto); } catch { return new Response("", { status: 400 }); }

  if (d.v !== 1 || !UUID.test(d.install_id || "") || !Array.isArray(d.eventos)
      || d.eventos.length === 0 || d.eventos.length > 200) {
    return new Response("", { status: 400 });
  }

  const eventos = d.eventos
    .filter((e) => e && EVENTOS.has(e.e) && Number.isInteger(e.t))
    .map((e) => ({ e: e.e, t: e.t, p: typeof e.p === "object" ? e.p : {} }));
  if (eventos.length === 0) return new Response("", { status: 400 });

  const dia = new Date().toISOString().slice(0, 10);
  const store = getStore("telemetria");
  await store.setJSON(`${dia}/${d.install_id}-${Date.now()}`, {
    install_id: d.install_id,
    app: String(d.app || "").slice(0, 20),
    os: String(d.os || "").slice(0, 40),
    eventos,
  });
  return new Response("", { status: 204 });
};
