import { API_URL } from "../services/api";

const TABS = [
  { id: "activos", label: "Activos" },
  { id: "prestamos", label: "Préstamos" },
  { id: "contratistas", label: "Contratistas" },
  { id: "bodegas", label: "Bodegas" },
  { id: "categorias", label: "Categorías" },
];

export default function Navbar({ activeTab, onChangeTab, user, onLogout }) {
  return (
    <header className="bg-slate-900 text-white shadow">
      <div className="max-w-7xl mx-auto px-4 py-3 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <span className="font-bold text-lg tracking-tight">BuildCorp</span>
          <span className="text-xs px-2 py-0.5 rounded bg-amber-500 text-slate-950 font-semibold">
            API + JWT
          </span>
          <span className="hidden md:inline text-xs text-slate-400">
            {API_URL}
          </span>
        </div>

        <nav className="flex flex-wrap gap-1.5">
          {TABS.map((tab) => (
            <button
              key={tab.id}
              onClick={() => onChangeTab(tab.id)}
              className={`px-3 py-1.5 rounded-lg text-sm font-medium transition ${
                activeTab === tab.id
                  ? "bg-white text-slate-900"
                  : "text-slate-300 hover:bg-slate-800 hover:text-white"
              }`}
            >
              {tab.label}
            </button>
          ))}
        </nav>

        <div className="flex items-center gap-3">
          <div className="text-right leading-tight">
            <div className="text-sm font-semibold">{user.username}</div>
            <div className="text-xs text-amber-300">{user.rol}</div>
          </div>
          <button
            onClick={onLogout}
            className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-red-600 text-xs font-semibold transition"
          >
            Salir
          </button>
        </div>
      </div>
    </header>
  );
}
