import { useCallback, useEffect, useState } from "react";
import LoginForm from "./components/LoginForm";
import Navbar from "./components/Navbar";
import {
  apiRequest,
  clearTokens,
  getAccessToken,
  setApiTraceListener,
} from "./services/api";

const ESTADOS_ACTIVO = [
  { value: "DISPONIBLE", label: "Disponible" },
  { value: "EN_USO", label: "En uso" },
  { value: "MANTENIMIENTO", label: "Mantenimiento" },
  { value: "BAJA", label: "Dado de baja" },
];

const BADGE_ESTADO = {
  DISPONIBLE: "bg-emerald-100 text-emerald-800",
  EN_USO: "bg-blue-100 text-blue-800",
  MANTENIMIENTO: "bg-amber-100 text-amber-800",
  BAJA: "bg-slate-200 text-slate-700",
  ACTIVO: "bg-blue-100 text-blue-800",
  DEVUELTO: "bg-emerald-100 text-emerald-800",
  ATRASADO: "bg-red-100 text-red-800",
};

function todayISO() {
  return new Date().toISOString().slice(0, 10);
}

function addDaysISO(days) {
  const d = new Date();
  d.setDate(d.getDate() + days);
  return d.toISOString().slice(0, 10);
}

export default function App() {
  const [user, setUser] = useState(null);
  const [checkingSession, setCheckingSession] = useState(true);
  const [activeTab, setActiveTab] = useState("activos");

  const [categorias, setCategorias] = useState([]);
  const [bodegas, setBodegas] = useState([]);
  const [contratistas, setContratistas] = useState([]);
  const [activos, setActivos] = useState([]);
  const [prestamos, setPrestamos] = useState([]);

  const [loading, setLoading] = useState(false);
  const [feedback, setFeedback] = useState({ type: "", text: "" });
  const [lastTrace, setLastTrace] = useState(null);
  const [showTrace, setShowTrace] = useState(false);

  // Formularios
  const [catForm, setCatForm] = useState({ id: null, nombre: "", descripcion: "", activa: true });
  const [bodForm, setBodForm] = useState({ id: null, codigo: "", nombre: "", ciudad: "", direccion: "", activa: true });
  const [conForm, setConForm] = useState({ id: null, rut: "", razon_social: "", email: "", telefono: "", bloqueado: false });
  const [actForm, setActForm] = useState({
    id: null,
    codigo: "",
    nombre: "",
    numero_serie: "",
    categoria: "",
    bodega: "",
    estado: "DISPONIBLE",
    tarifa_diaria: "15000",
    archivo: null,
  });
  const [presForm, setPresForm] = useState({
    activo: "",
    contratista: "",
    fecha_entrega: todayISO(),
    fecha_compromiso: addDaysISO(5),
    observaciones: "",
  });

  useEffect(() => {
    setApiTraceListener(setLastTrace);
    return () => setApiTraceListener(null);
  }, []);

  const loadAll = useCallback(async () => {
    setLoading(true);
    try {
      const [cRes, bRes, conRes, aRes, pRes] = await Promise.all([
        apiRequest("/categorias/"),
        apiRequest("/bodegas/"),
        apiRequest("/contratistas/"),
        apiRequest("/activos/"),
        apiRequest("/prestamos/"),
      ]);
      setCategorias(cRes.results || cRes);
      setBodegas(bRes.results || bRes);
      setContratistas(conRes.results || conRes);
      setActivos(aRes.results || aRes);
      setPrestamos(pRes.results || pRes);
    } catch (err) {
      setFeedback({ type: "error", text: err.message });
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const bootstrap = async () => {
      if (!getAccessToken()) {
        setCheckingSession(false);
        return;
      }
      try {
        const perfil = await apiRequest("/auth/me/");
        setUser(perfil);
      } catch {
        clearTokens();
      } finally {
        setCheckingSession(false);
      }
    };
    bootstrap();
  }, []);

  useEffect(() => {
    if (user) {
      loadAll();
    }
  }, [user, loadAll]);

  const handleLogout = () => {
    clearTokens();
    setUser(null);
    setFeedback({ type: "", text: "" });
  };

  const notify = (type, text) => setFeedback({ type, text });

  // ---------------- CRUD Categorías ----------------
  const saveCategoria = async (e) => {
    e.preventDefault();
    try {
      const payload = { nombre: catForm.nombre, descripcion: catForm.descripcion, activa: catForm.activa };
      if (catForm.id) {
        await apiRequest(`/categorias/${catForm.id}/`, { method: "PATCH", body: payload });
        notify("success", "Categoría actualizada en PostgreSQL.");
      } else {
        await apiRequest("/categorias/", { method: "POST", body: payload });
        notify("success", "Categoría creada en PostgreSQL.");
      }
      setCatForm({ id: null, nombre: "", descripcion: "", activa: true });
      await loadAll();
    } catch (err) {
      notify("error", err.message);
    }
  };

  // ---------------- CRUD Bodegas ----------------
  const saveBodega = async (e) => {
    e.preventDefault();
    try {
      const payload = {
        codigo: bodForm.codigo,
        nombre: bodForm.nombre,
        ciudad: bodForm.ciudad,
        direccion: bodForm.direccion,
        activa: bodForm.activa,
      };
      if (bodForm.id) {
        await apiRequest(`/bodegas/${bodForm.id}/`, { method: "PATCH", body: payload });
        notify("success", "Bodega actualizada.");
      } else {
        await apiRequest("/bodegas/", { method: "POST", body: payload });
        notify("success", "Bodega creada.");
      }
      setBodForm({ id: null, codigo: "", nombre: "", ciudad: "", direccion: "", activa: true });
      await loadAll();
    } catch (err) {
      notify("error", err.message);
    }
  };

  // ---------------- CRUD Contratistas ----------------
  const saveContratista = async (e) => {
    e.preventDefault();
    try {
      const payload = {
        rut: conForm.rut,
        razon_social: conForm.razon_social,
        email: conForm.email,
        telefono: conForm.telefono,
        bloqueado: conForm.bloqueado,
      };
      if (conForm.id) {
        await apiRequest(`/contratistas/${conForm.id}/`, { method: "PATCH", body: payload });
        notify("success", "Contratista actualizado.");
      } else {
        await apiRequest("/contratistas/", { method: "POST", body: payload });
        notify("success", "Contratista creado.");
      }
      setConForm({ id: null, rut: "", razon_social: "", email: "", telefono: "", bloqueado: false });
      await loadAll();
    } catch (err) {
      notify("error", err.message);
    }
  };

  const toggleBloqueoContratista = async (c) => {
    try {
      await apiRequest(`/contratistas/${c.id}/`, {
        method: "PATCH",
        body: { bloqueado: !c.bloqueado },
      });
      notify("success", `Contratista ${!c.bloqueado ? "bloqueado" : "desbloqueado"}.`);
      await loadAll();
    } catch (err) {
      notify("error", err.message);
    }
  };

  // ---------------- CRUD Activos ----------------
  const saveActivo = async (e) => {
    e.preventDefault();
    try {
      const formData = new FormData();
      formData.append("codigo", actForm.codigo);
      formData.append("nombre", actForm.nombre);
      formData.append("numero_serie", actForm.numero_serie);
      formData.append("categoria", actForm.categoria);
      formData.append("bodega", actForm.bodega);
      formData.append("estado", actForm.estado);
      formData.append("tarifa_diaria", actForm.tarifa_diaria);
      if (actForm.archivo) {
        formData.append("ficha_archivo", actForm.archivo);
      }

      if (actForm.id) {
        await apiRequest(`/activos/${actForm.id}/`, {
          method: "PATCH",
          body: formData,
          isFormData: true,
        });
        notify("success", "Activo actualizado.");
      } else {
        await apiRequest("/activos/", {
          method: "POST",
          body: formData,
          isFormData: true,
        });
        notify("success", "Activo creado.");
      }
      setActForm({
        id: null,
        codigo: "",
        nombre: "",
        numero_serie: "",
        categoria: "",
        bodega: "",
        estado: "DISPONIBLE",
        tarifa_diaria: "15000",
        archivo: null,
      });
      await loadAll();
    } catch (err) {
      notify("error", err.message);
    }
  };

  const openActivoArchivo = async (activoId) => {
    try {
      const data = await apiRequest(`/activos/${activoId}/archivo-url/`);
      window.open(data.url, "_blank", "noopener,noreferrer");
    } catch (err) {
      notify("error", err.message);
    }
  };

  // ---------------- CRUD Préstamos ----------------
  const createPrestamo = async (e) => {
    e.preventDefault();
    try {
      await apiRequest("/prestamos/", {
        method: "POST",
        body: {
          activo: Number(presForm.activo),
          contratista: Number(presForm.contratista),
          fecha_entrega: presForm.fecha_entrega,
          fecha_compromiso: presForm.fecha_compromiso,
          observaciones: presForm.observaciones,
        },
      });
      notify("success", "Préstamo registrado y activo marcado como EN_USO.");
      setPresForm({
        activo: "",
        contratista: "",
        fecha_entrega: todayISO(),
        fecha_compromiso: addDaysISO(5),
        observaciones: "",
      });
      await loadAll();
    } catch (err) {
      notify("error", err.message);
    }
  };

  const devolverPrestamo = async (prestamo) => {
    try {
      await apiRequest(`/prestamos/${prestamo.id}/`, {
        method: "PATCH",
        body: { estado: "DEVUELTO", fecha_devolucion: todayISO() },
      });
      notify("success", `Préstamo #${prestamo.id} devuelto. Herramienta disponible.`);
      await loadAll();
    } catch (err) {
      notify("error", err.message);
    }
  };

  // ---------------- Delete genérico ----------------
  const deleteResource = async (endpoint, label) => {
    if (!window.confirm(`¿Eliminar ${label}?`)) return;
    try {
      await apiRequest(endpoint, { method: "DELETE" });
      notify("success", `${label} eliminado.`);
      await loadAll();
    } catch (err) {
      notify("error", err.message);
    }
  };

  if (checkingSession) {
    return <div className="min-h-screen flex items-center justify-center text-slate-600">Cargando sesión...</div>;
  }

  if (!user) {
    return <LoginForm onLoginSuccess={setUser} />;
  }

  const activosDisponibles = activos.filter((a) => a.estado === "DISPONIBLE");

  return (
    <div className="min-h-screen bg-slate-50">
      <Navbar
        activeTab={activeTab}
        onChangeTab={setActiveTab}
        user={user}
        onLogout={handleLogout}
      />

      <main className="max-w-7xl mx-auto px-4 py-6 space-y-6">
        {/* Resumen rápido */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div className="bg-white rounded-xl border border-slate-200 p-4">
            <div className="text-xs text-slate-500">Total Activos</div>
            <div className="text-2xl font-bold">{activos.length}</div>
          </div>
          <div className="bg-white rounded-xl border border-slate-200 p-4">
            <div className="text-xs text-slate-500">Disponibles</div>
            <div className="text-2xl font-bold text-emerald-700">{activosDisponibles.length}</div>
          </div>
          <div className="bg-white rounded-xl border border-slate-200 p-4">
            <div className="text-xs text-slate-500">Préstamos Activos</div>
            <div className="text-2xl font-bold text-blue-700">
              {prestamos.filter((p) => p.estado === "ACTIVO").length}
            </div>
          </div>
          <div className="bg-white rounded-xl border border-slate-200 p-4">
            <div className="text-xs text-slate-500">Contratistas</div>
            <div className="text-2xl font-bold">{contratistas.length}</div>
          </div>
        </div>

        {/* Alerta de feedback */}
        {feedback.text && (
          <div
            className={`p-3 rounded-xl border text-sm flex items-center justify-between ${
              feedback.type === "error"
                ? "bg-red-50 border-red-200 text-red-700"
                : "bg-emerald-50 border-emerald-200 text-emerald-800"
            }`}
          >
            <span>{feedback.text}</span>
            <button onClick={() => setFeedback({ type: "", text: "" })} className="font-bold ml-4">
              ×
            </button>
          </div>
        )}

        {/* TAB: ACTIVOS */}
        {activeTab === "activos" && (
          <div className="grid lg:grid-cols-3 gap-6">
            <form onSubmit={saveActivo} className="bg-white rounded-xl border border-slate-200 p-5 space-y-3 h-fit">
              <h2 className="font-bold text-lg">{actForm.id ? "Editar Activo" : "Nuevo Activo"}</h2>
              <input
                required
                placeholder="Código (ej: HER-010)"
                value={actForm.codigo}
                onChange={(e) => setActForm({ ...actForm, codigo: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
              <input
                required
                placeholder="Nombre herramienta"
                value={actForm.nombre}
                onChange={(e) => setActForm({ ...actForm, nombre: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
              <input
                placeholder="N° de serie"
                value={actForm.numero_serie}
                onChange={(e) => setActForm({ ...actForm, numero_serie: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
              <select
                required
                value={actForm.categoria}
                onChange={(e) => setActForm({ ...actForm, categoria: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                <option value="">Selecciona categoría...</option>
                {categorias.map((c) => (
                  <option key={c.id} value={c.id}>{c.nombre}</option>
                ))}
              </select>
              <select
                required
                value={actForm.bodega}
                onChange={(e) => setActForm({ ...actForm, bodega: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                <option value="">Selecciona bodega...</option>
                {bodegas.map((b) => (
                  <option key={b.id} value={b.id}>{b.codigo} - {b.nombre}</option>
                ))}
              </select>
              <div className="grid grid-cols-2 gap-2">
                <select
                  value={actForm.estado}
                  onChange={(e) => setActForm({ ...actForm, estado: e.target.value })}
                  className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
                >
                  {ESTADOS_ACTIVO.map((es) => (
                    <option key={es.value} value={es.value}>{es.label}</option>
                  ))}
                </select>
                <input
                  type="number"
                  min="1"
                  required
                  placeholder="Tarifa diaria"
                  value={actForm.tarifa_diaria}
                  onChange={(e) => setActForm({ ...actForm, tarifa_diaria: e.target.value })}
                  className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs text-slate-600 mb-1">Ficha técnica (PDF/Imagen S3)</label>
                <input
                  type="file"
                  accept=".pdf,.png,.jpg,.jpeg,.webp"
                  onChange={(e) => setActForm({ ...actForm, archivo: e.target.files?.[0] || null })}
                  className="w-full text-xs text-slate-600"
                />
              </div>
              <div className="flex gap-2">
                <button className="flex-1 bg-slate-900 text-white rounded-lg py-2 text-sm font-semibold hover:bg-slate-800">
                  {actForm.id ? "Guardar cambios" : "Crear activo"}
                </button>
                {actForm.id && (
                  <button
                    type="button"
                    onClick={() =>
                      setActForm({
                        id: null,
                        codigo: "",
                        nombre: "",
                        numero_serie: "",
                        categoria: "",
                        bodega: "",
                        estado: "DISPONIBLE",
                        tarifa_diaria: "15000",
                        archivo: null,
                      })
                    }
                    className="px-3 py-2 rounded-lg border text-sm"
                  >
                    Cancelar
                  </button>
                )}
              </div>
            </form>

            <div className="lg:col-span-2 bg-white rounded-xl border border-slate-200 overflow-x-auto">
              <div className="p-4 border-b flex justify-between items-center">
                <h2 className="font-bold text-lg">Catálogo de Activos</h2>
                {loading && <span className="text-xs text-slate-400">Actualizando...</span>}
              </div>
              <table className="w-full text-sm text-left">
                <thead className="bg-slate-50 text-slate-600 text-xs uppercase">
                  <tr>
                    <th className="px-4 py-3">Código</th>
                    <th className="px-4 py-3">Herramienta</th>
                    <th className="px-4 py-3">Categoría / Bodega</th>
                    <th className="px-4 py-3">Estado</th>
                    <th className="px-4 py-3">Tarifa</th>
                    <th className="px-4 py-3 text-right">Acciones</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {activos.map((a) => (
                    <tr key={a.id} className="hover:bg-slate-50">
                      <td className="px-4 py-3 font-mono font-semibold">{a.codigo}</td>
                      <td className="px-4 py-3">
                        <div className="font-medium">{a.nombre}</div>
                        {a.ficha_url && (
                          <button
                            onClick={() => openActivoArchivo(a.id)}
                            className="text-xs text-indigo-600 hover:underline mt-0.5"
                          >
                            Ver archivo (S3)
                          </button>
                        )}
                      </td>
                      <td className="px-4 py-3 text-xs text-slate-600">
                        <div>{a.categoria_nombre}</div>
                        <div>{a.bodega_nombre}</div>
                      </td>
                      <td className="px-4 py-3">
                        <span className={`px-2 py-0.5 rounded-full text-xs font-semibold ${BADGE_ESTADO[a.estado] || ""}`}>
                          {a.estado}
                        </span>
                      </td>
                      <td className="px-4 py-3">${Number(a.tarifa_diaria).toLocaleString("es-CL")}</td>
                      <td className="px-4 py-3 text-right space-x-2">
                        <button
                          onClick={() =>
                            setActForm({
                              id: a.id,
                              codigo: a.codigo,
                              nombre: a.nombre,
                              numero_serie: a.numero_serie || "",
                              categoria: String(a.categoria),
                              bodega: String(a.bodega),
                              estado: a.estado,
                              tarifa_diaria: String(a.tarifa_diaria),
                              archivo: null,
                            })
                          }
                          className="text-xs text-slate-700 hover:underline"
                        >
                          Editar
                        </button>
                        <button
                          onClick={() => deleteResource(`/activos/${a.id}/`, `activo ${a.codigo}`)}
                          className="text-xs text-red-600 hover:underline"
                        >
                          Eliminar
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* TAB: PRÉSTAMOS */}
        {activeTab === "prestamos" && (
          <div className="grid lg:grid-cols-3 gap-6">
            <form onSubmit={createPrestamo} className="bg-white rounded-xl border border-slate-200 p-5 space-y-3 h-fit">
              <h2 className="font-bold text-lg">Registrar Préstamo</h2>
              <select
                required
                value={presForm.activo}
                onChange={(e) => setPresForm({ ...presForm, activo: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                <option value="">Selecciona herramienta...</option>
                {activos.map((a) => (
                  <option key={a.id} value={a.id}>
                    {a.codigo} - {a.nombre} ({a.estado})
                  </option>
                ))}
              </select>
              <select
                required
                value={presForm.contratista}
                onChange={(e) => setPresForm({ ...presForm, contratista: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                <option value="">Selecciona contratista...</option>
                {contratistas.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.razon_social} {c.bloqueado ? "(BLOQUEADO)" : ""}
                  </option>
                ))}
              </select>
              <div className="grid grid-cols-2 gap-2">
                <div>
                  <label className="text-xs text-slate-600">Entrega</label>
                  <input
                    type="date"
                    required
                    value={presForm.fecha_entrega}
                    onChange={(e) => setPresForm({ ...presForm, fecha_entrega: e.target.value })}
                    className="w-full rounded-lg border border-slate-300 px-2 py-1.5 text-sm"
                  />
                </div>
                <div>
                  <label className="text-xs text-slate-600">Compromiso</label>
                  <input
                    type="date"
                    required
                    value={presForm.fecha_compromiso}
                    onChange={(e) => setPresForm({ ...presForm, fecha_compromiso: e.target.value })}
                    className="w-full rounded-lg border border-slate-300 px-2 py-1.5 text-sm"
                  />
                </div>
              </div>
              <textarea
                rows="2"
                placeholder="Observaciones..."
                value={presForm.observaciones}
                onChange={(e) => setPresForm({ ...presForm, observaciones: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
              <button className="w-full bg-slate-900 text-white rounded-lg py-2 text-sm font-semibold hover:bg-slate-800">
                Crear préstamo
              </button>
            </form>

            <div className="lg:col-span-2 bg-white rounded-xl border border-slate-200 overflow-x-auto">
              <div className="p-4 border-b">
                <h2 className="font-bold text-lg">Préstamos Registrados</h2>
              </div>
              <table className="w-full text-sm text-left">
                <thead className="bg-slate-50 text-slate-600 text-xs uppercase">
                  <tr>
                    <th className="px-4 py-3">ID</th>
                    <th className="px-4 py-3">Activo</th>
                    <th className="px-4 py-3">Contratista</th>
                    <th className="px-4 py-3">Fechas</th>
                    <th className="px-4 py-3">Monto Est.</th>
                    <th className="px-4 py-3">Estado</th>
                    <th className="px-4 py-3 text-right">Acciones</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {prestamos.map((p) => (
                    <tr key={p.id} className="hover:bg-slate-50">
                      <td className="px-4 py-3 font-mono">#{p.id}</td>
                      <td className="px-4 py-3">
                        <div className="font-semibold">{p.activo_codigo}</div>
                        <div className="text-xs text-slate-500">{p.activo_nombre}</div>
                      </td>
                      <td className="px-4 py-3">{p.contratista_nombre}</td>
                      <td className="px-4 py-3 text-xs text-slate-600">
                        <div>Ent: {p.fecha_entrega}</div>
                        <div>Comp: {p.fecha_compromiso}</div>
                      </td>
                      <td className="px-4 py-3">${Number(p.monto_estimado).toLocaleString("es-CL")}</td>
                      <td className="px-4 py-3">
                        <span className={`px-2 py-0.5 rounded-full text-xs font-semibold ${BADGE_ESTADO[p.estado] || ""}`}>
                          {p.estado}
                        </span>
                      </td>
                      <td className="px-4 py-3 text-right space-x-2">
                        {p.estado !== "DEVUELTO" && (
                          <button
                            onClick={() => devolverPrestamo(p)}
                            className="text-xs text-emerald-700 font-semibold hover:underline"
                          >
                            Devolver
                          </button>
                        )}
                        <button
                          onClick={() => deleteResource(`/prestamos/${p.id}/`, `préstamo #${p.id}`)}
                          className="text-xs text-red-600 hover:underline"
                        >
                          Eliminar
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* TAB: CONTRATISTAS */}
        {activeTab === "contratistas" && (
          <div className="grid lg:grid-cols-3 gap-6">
            <form onSubmit={saveContratista} className="bg-white rounded-xl border border-slate-200 p-5 space-y-3 h-fit">
              <h2 className="font-bold text-lg">{conForm.id ? "Editar Contratista" : "Nuevo Contratista"}</h2>
              <input
                required
                placeholder="RUT (ej: 76123456-K)"
                value={conForm.rut}
                onChange={(e) => setConForm({ ...conForm, rut: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
              <input
                required
                placeholder="Razón Social"
                value={conForm.razon_social}
                onChange={(e) => setConForm({ ...conForm, razon_social: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
              <input
                type="email"
                required
                placeholder="Email"
                value={conForm.email}
                onChange={(e) => setConForm({ ...conForm, email: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
              <input
                placeholder="Teléfono"
                value={conForm.telefono}
                onChange={(e) => setConForm({ ...conForm, telefono: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
              <label className="flex items-center gap-2 text-sm">
                <input
                  type="checkbox"
                  checked={conForm.bloqueado}
                  onChange={(e) => setConForm({ ...conForm, bloqueado: e.target.checked })}
                />
                Bloqueado
              </label>
              <button className="w-full bg-slate-900 text-white rounded-lg py-2 text-sm font-semibold">
                {conForm.id ? "Guardar cambios" : "Crear contratista"}
              </button>
            </form>

            <div className="lg:col-span-2 bg-white rounded-xl border border-slate-200 overflow-x-auto">
              <div className="p-4 border-b">
                <h2 className="font-bold text-lg">Contratistas</h2>
              </div>
              <table className="w-full text-sm text-left">
                <thead className="bg-slate-50 text-slate-600 text-xs uppercase">
                  <tr>
                    <th className="px-4 py-3">RUT</th>
                    <th className="px-4 py-3">Razón Social</th>
                    <th className="px-4 py-3">Email</th>
                    <th className="px-4 py-3">Estado</th>
                    <th className="px-4 py-3 text-right">Acciones</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {contratistas.map((c) => (
                    <tr key={c.id} className="hover:bg-slate-50">
                      <td className="px-4 py-3 font-mono">{c.rut}</td>
                      <td className="px-4 py-3 font-medium">{c.razon_social}</td>
                      <td className="px-4 py-3 text-slate-600">{c.email}</td>
                      <td className="px-4 py-3">
                        <span
                          className={`px-2 py-0.5 rounded-full text-xs font-semibold ${
                            c.bloqueado ? "bg-red-100 text-red-800" : "bg-emerald-100 text-emerald-800"
                          }`}
                        >
                          {c.bloqueado ? "Bloqueado" : "Habilitado"}
                        </span>
                      </td>
                      <td className="px-4 py-3 text-right space-x-2">
                        <button
                          onClick={() => toggleBloqueoContratista(c)}
                          className="text-xs text-amber-700 hover:underline"
                        >
                          {c.bloqueado ? "Desbloquear" : "Bloquear"}
                        </button>
                        <button
                          onClick={() => setConForm({ ...c })}
                          className="text-xs text-slate-700 hover:underline"
                        >
                          Editar
                        </button>
                        <button
                          onClick={() => deleteResource(`/contratistas/${c.id}/`, c.razon_social)}
                          className="text-xs text-red-600 hover:underline"
                        >
                          Eliminar
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* TAB: BODEGAS */}
        {activeTab === "bodegas" && (
          <div className="grid lg:grid-cols-3 gap-6">
            <form onSubmit={saveBodega} className="bg-white rounded-xl border border-slate-200 p-5 space-y-3 h-fit">
              <h2 className="font-bold text-lg">{bodForm.id ? "Editar Bodega" : "Nueva Bodega"}</h2>
              <input
                required
                placeholder="Código (ej: BOD-03)"
                value={bodForm.codigo}
                onChange={(e) => setBodForm({ ...bodForm, codigo: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
              <input
                required
                placeholder="Nombre"
                value={bodForm.nombre}
                onChange={(e) => setBodForm({ ...bodForm, nombre: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
              <input
                required
                placeholder="Ciudad"
                value={bodForm.ciudad}
                onChange={(e) => setBodForm({ ...bodForm, ciudad: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
              <input
                placeholder="Dirección"
                value={bodForm.direccion}
                onChange={(e) => setBodForm({ ...bodForm, direccion: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
              <button className="w-full bg-slate-900 text-white rounded-lg py-2 text-sm font-semibold">
                {bodForm.id ? "Guardar cambios" : "Crear bodega"}
              </button>
            </form>

            <div className="lg:col-span-2 bg-white rounded-xl border border-slate-200 overflow-x-auto">
              <div className="p-4 border-b">
                <h2 className="font-bold text-lg">Bodegas</h2>
              </div>
              <table className="w-full text-sm text-left">
                <thead className="bg-slate-50 text-slate-600 text-xs uppercase">
                  <tr>
                    <th className="px-4 py-3">Código</th>
                    <th className="px-4 py-3">Nombre</th>
                    <th className="px-4 py-3">Ciudad</th>
                    <th className="px-4 py-3 text-right">Acciones</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {bodegas.map((b) => (
                    <tr key={b.id} className="hover:bg-slate-50">
                      <td className="px-4 py-3 font-mono">{b.codigo}</td>
                      <td className="px-4 py-3 font-medium">{b.nombre}</td>
                      <td className="px-4 py-3 text-slate-600">{b.ciudad}</td>
                      <td className="px-4 py-3 text-right space-x-2">
                        <button onClick={() => setBodForm({ ...b })} className="text-xs text-slate-700 hover:underline">
                          Editar
                        </button>
                        <button
                          onClick={() => deleteResource(`/bodegas/${b.id}/`, b.nombre)}
                          className="text-xs text-red-600 hover:underline"
                        >
                          Eliminar
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* TAB: CATEGORÍAS */}
        {activeTab === "categorias" && (
          <div className="grid lg:grid-cols-3 gap-6">
            <form onSubmit={saveCategoria} className="bg-white rounded-xl border border-slate-200 p-5 space-y-3 h-fit">
              <h2 className="font-bold text-lg">{catForm.id ? "Editar Categoría" : "Nueva Categoría"}</h2>
              <input
                required
                placeholder="Nombre categoría"
                value={catForm.nombre}
                onChange={(e) => setCatForm({ ...catForm, nombre: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
              <input
                placeholder="Descripción"
                value={catForm.descripcion}
                onChange={(e) => setCatForm({ ...catForm, descripcion: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
              <button className="w-full bg-slate-900 text-white rounded-lg py-2 text-sm font-semibold">
                {catForm.id ? "Guardar cambios" : "Crear categoría"}
              </button>
            </form>

            <div className="lg:col-span-2 bg-white rounded-xl border border-slate-200 overflow-x-auto">
              <div className="p-4 border-b">
                <h2 className="font-bold text-lg">Categorías</h2>
              </div>
              <table className="w-full text-sm text-left">
                <thead className="bg-slate-50 text-slate-600 text-xs uppercase">
                  <tr>
                    <th className="px-4 py-3">ID</th>
                    <th className="px-4 py-3">Nombre</th>
                    <th className="px-4 py-3">Descripción</th>
                    <th className="px-4 py-3 text-right">Acciones</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {categorias.map((c) => (
                    <tr key={c.id} className="hover:bg-slate-50">
                      <td className="px-4 py-3 font-mono">{c.id}</td>
                      <td className="px-4 py-3 font-medium">{c.nombre}</td>
                      <td className="px-4 py-3 text-slate-600">{c.descripcion}</td>
                      <td className="px-4 py-3 text-right space-x-2">
                        <button onClick={() => setCatForm({ ...c })} className="text-xs text-slate-700 hover:underline">
                          Editar
                        </button>
                        <button
                          onClick={() => deleteResource(`/categorias/${c.id}/`, c.nombre)}
                          className="text-xs text-red-600 hover:underline"
                        >
                          Eliminar
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* Visor colapsable de la última respuesta HTTP + JSON (útil en la defensa de 1 min) */}
        <section className="bg-white rounded-xl border border-slate-200">
          <button
            type="button"
            onClick={() => setShowTrace(!showTrace)}
            className="w-full px-4 py-3 text-left flex items-center justify-between text-sm font-semibold text-slate-700"
          >
            <span>
              Última respuesta API (HTTP + JSON)
              {lastTrace ? ` — ${lastTrace.method} ${lastTrace.status} (${lastTrace.timestamp})` : ""}
            </span>
            <span className="text-xs text-slate-500">{showTrace ? "Ocultar" : "Mostrar"}</span>
          </button>
          {showTrace && lastTrace && (
            <div className="px-4 pb-4 border-t border-slate-100">
              <div className="text-xs text-slate-500 py-2 font-mono">{lastTrace.url}</div>
              <pre className="bg-slate-900 text-emerald-300 text-xs p-3 rounded-lg overflow-x-auto max-h-64">
                {JSON.stringify(lastTrace.data, null, 2)}
              </pre>
            </div>
          )}
        </section>
      </main>
    </div>
  );
}
