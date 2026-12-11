"""Convierte DashboardCreditos.jsx en la versión para el artefacto de claude.ai.

Cambios: React y lucide-react como variables globales (UMD), clientes en la base de datos
compartida del artefacto (o localStorage fuera de claude.ai), descargas a través del visor,
contacto como texto seleccionable y modo solo lectura para quien no puede editar.

Uso: python3 adaptar.py ../DashboardCreditos.jsx salida.jsx
"""
import re
import sys

src, out = sys.argv[1], sys.argv[2]
s = open(src, encoding='utf-8').read()


def rep(old, new):
    global s
    assert s.count(old) == 1, f'No se encontró exactamente una vez: {old[:80]!r}'
    s = s.replace(old, new)


# 1. Imports -> globales UMD
start = s.index('import React')
end = s.index("} from 'lucide-react';") + len("} from 'lucide-react';")
icons = re.search(r"import \{([^}]*)\} from 'lucide-react'", s[start:end]).group(1)
s = s[:start] + 'const { useCallback, useEffect, useMemo, useRef, useState } = React;\nconst {' + icons + '} = LucideReact;' + s[end:]

# 2. Descargas a través del visor
rep('''function downloadBlob(content, filename, type) {
  const blob = content instanceof Blob ? content : new Blob([content], { type });''', '''// Dentro de claude.ai las descargas pasan por el visor (el usuario confirma); fuera, enlace normal.
async function downloadBlob(content, filename, type) {
  const downloads = window.claude?.use ? await window.claude.use('downloads').catch(() => null) : null;
  if (downloads) {
    try {
      await downloads.save({ filename, data: content });
      return true;
    } catch (err) {
      if (err?.code === 'declined') return false;
      throw new Error(err?.code === 'rate_limited' ? 'Ya hay una descarga esperando confirmación.' : 'Las descargas no están disponibles en esta vista.');
    }
  }
  const blob = content instanceof Blob ? content : new Blob([content], { type });''')
rep('''  setTimeout(() => URL.revokeObjectURL(url), 1000);
}''', '''  setTimeout(() => URL.revokeObjectURL(url), 1000);
  return true;
}''')
rep('function descargarPlantilla() {', 'async function descargarPlantilla() {')
rep("  downloadBlob(buildCSV(rows), 'plantilla_creditos_vivienda.csv', 'text/csv;charset=utf-8');\n}",
    "  return downloadBlob(buildCSV(rows), 'plantilla_creditos_vivienda.csv', 'text/csv;charset=utf-8');\n}")
rep('function loadClientes() {', 'function loadLocal() {')
rep('bg-slate-900/50 p-0 backdrop-blur-sm', 'bg-black/60 p-0 backdrop-blur-sm')

# 3. Contacto como texto (los enlaces tel:/mailto: no son fiables dentro del artefacto)
rep('''{c.telefono ? <a href={`tel:${c.telefono}`} className="whitespace-nowrap tabular-nums text-slate-700 hover:text-blue-600">{c.telefono}</a> : <span className="text-slate-400">—</span>}
                      {c.email && <a href={`mailto:${c.email}`} className="block max-w-[200px] truncate text-xs text-slate-500 hover:text-blue-600" title={c.email}>{c.email}</a>}''', '''{c.telefono ? <span className="select-all whitespace-nowrap tabular-nums text-slate-700">{c.telefono}</span> : <span className="text-slate-400">—</span>}
                      {c.email && <span className="block max-w-[200px] select-all truncate text-xs text-slate-500" title={c.email}>{c.email}</span>}''')

# 4. Almacenamiento: base de datos compartida del artefacto
rep('  const [clientes, setClientes] = useState(loadClientes);', '''  const [clientes, setClientes] = useState([]);
  const [modo, setModo] = useState('cargando'); // 'compartido' | 'local'
  const [puedeEditar, setPuedeEditar] = useState(true);
  const [guardando, setGuardando] = useState(false);
  const coleccionRef = useRef(null);''')
rep('''  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(clientes));
    } catch {
      /* sin almacenamiento: los cambios duran mientras la página esté abierta */
    }
  }, [clientes]);''', '''  // Conecta con la base de datos del artefacto; si no está disponible, trabaja en este navegador.
  useEffect(() => {
    let cancelado = false;
    let unsub = null;
    (async () => {
      const db = window.claude?.use ? await window.claude.use('db').catch(() => null) : null;
      if (cancelado) return;
      if (!db) {
        setClientes(loadLocal());
        setModo('local');
        return;
      }
      const col = db.collection('clientes');
      coleccionRef.current = col;
      unsub = col.onSnapshot(
        (snap) => {
          setClientes(snap.docs.map((d) => ({ ...d.data(), id: d.id })));
          setModo('compartido');
        },
        (err) => {
          if (err.code === 'revoked' || err.code === 'not_granted') setPuedeEditar(false);
          setModo('compartido');
        },
      );
      const user = await window.claude.use('user').catch(() => null);
      const puede = user ? await user.can('data.write').catch(() => null) : null;
      if (!cancelado && puede === false) setPuedeEditar(false);
    })();
    return () => {
      cancelado = true;
      if (unsub) unsub();
    };
  }, []);

  useEffect(() => {
    if (modo !== 'local') return;
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(clientes));
    } catch {
      /* sin almacenamiento: los cambios duran mientras la página esté abierta */
    }
  }, [clientes, modo]);

  // Escrituras en la base compartida (en modo local no hacen nada).
  const sinId = ({ id, ...rest }) => rest;
  const escribir = async (tareas) => {
    const col = coleccionRef.current;
    if (!col || !tareas.length) return true;
    setGuardando(true);
    let fallos = 0;
    let i = 0;
    const trabajador = async () => {
      while (i < tareas.length) {
        const t = tareas[i++];
        try {
          if (t.borrar) await col.doc(t.id).delete();
          else await col.doc(t.id).set(sinId(t.cliente));
        } catch (err) {
          if (err?.code === 'invalid_argument') setPuedeEditar(false);
          fallos += 1;
        }
      }
    };
    await Promise.all(Array.from({ length: Math.min(4, tareas.length) }, trabajador));
    setGuardando(false);
    if (fallos) notify(`No se pudieron guardar ${fallos} ${fallos === 1 ? 'cambio' : 'cambios'}. Revisa que tengas permiso para editar.`, 'error');
    return fallos === 0;
  };''')
rep('''  const guardarCliente = (data) => {
    if (editing) {
      setClientes((list) => list.map((c) => (c.id === editing.id ? { ...data, id: editing.id } : c)));
      notify(`Cliente «${data.nombre}» actualizado.`);
    } else {
      setClientes((list) => [{ ...data, id: uid() }, ...list]);
      notify(`Cliente «${data.nombre}» creado.`);
    }''', '''  const guardarCliente = (data) => {
    if (editing) {
      const cliente = { ...data, id: editing.id };
      setClientes((list) => list.map((c) => (c.id === editing.id ? cliente : c)));
      escribir([{ id: cliente.id, cliente }]);
      notify(`Cliente «${data.nombre}» actualizado.`);
    } else {
      const cliente = { ...data, id: uid() };
      setClientes((list) => [cliente, ...list]);
      escribir([{ id: cliente.id, cliente }]);
      notify(`Cliente «${data.nombre}» creado.`);
    }''')
rep("  const puedeEditar = true; // en el artefacto depende del permiso de quien lo abre\n", '')
rep('''  const eliminarVarios = () => {
    const ids = new Set(borradoMasivo.ids);
    setClientes((list) => list.filter((c) => !ids.has(c.id)));''', '''  const eliminarVarios = () => {
    const ids = new Set(borradoMasivo.ids);
    setClientes((list) => list.filter((c) => !ids.has(c.id)));
    escribir([...ids].map((id) => ({ id, borrar: true })));''')
rep('    setClientes((list) => list.filter((c) => c.id !== toDelete.id));', '''    setClientes((list) => list.filter((c) => c.id !== toDelete.id));
    escribir([{ id: toDelete.id, borrar: true }]);''')
rep('''    setClientes(base);
    notify(''', '''    setClientes(base);
    const vigentes = new Set(base.map((c) => c.id));
    const cambiados = new Set(nuevos.map((n) => String(n.cedula).trim()));
    const tareas = base.filter((c) => cambiados.has(String(c.cedula).trim())).map((c) => ({ id: c.id, cliente: c }));
    if (mode === 'replace') clientes.filter((c) => !vigentes.has(c.id)).forEach((c) => tareas.push({ id: c.id, borrar: true }));
    escribir(tareas);
    notify(''')

# 5. Exportaciones con confirmación del visor
rep('  const exportarCSV = () => {', '  const exportarCSV = async () => {')
rep('''    downloadBlob(buildCSV([CAMPOS.map((c) => c.label), ...filtrados.map(clienteToRow)]), `creditos_vivienda_${todayISO()}.csv`, 'text/csv;charset=utf-8');
    notify(`${filtrados.length === 1 ? 'Exportado 1 registro' : `Exportados ${filtrados.length} registros`} a CSV.`);''', '''    try {
      const ok = await downloadBlob(buildCSV([CAMPOS.map((c) => c.label), ...filtrados.map(clienteToRow)]), `creditos_vivienda_${todayISO()}.csv`, 'text/csv;charset=utf-8');
      if (ok) notify(`${filtrados.length === 1 ? 'Exportado 1 registro' : `Exportados ${filtrados.length} registros`} a CSV.`);
    } catch (err) {
      notify(err.message, 'error');
    }''')
rep('''      downloadBlob(new Blob([out], { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' }), `creditos_vivienda_${todayISO()}.xlsx`);
      notify(`${filtrados.length === 1 ? 'Exportado 1 registro' : `Exportados ${filtrados.length} registros`} a Excel.`);
    } catch (err) {
      notify(`${err.message} Se descargó en CSV.`, 'error');
      exportarCSV();
    }''', '''      const ok = await downloadBlob(new Blob([out], { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' }), `creditos_vivienda_${todayISO()}.xlsx`);
      if (ok) notify(`${filtrados.length === 1 ? 'Exportado 1 registro' : `Exportados ${filtrados.length} registros`} a Excel.`);
    } catch (err) {
      notify(err.message, 'error');
    }''')
s = s.replace('onClick={descargarPlantilla}', "onClick={() => descargarPlantilla().catch((err) => notify(err.message, 'error'))}")
rep('''<button type="button" className={btn.secondary} onClick={() => descargarPlantilla().catch((err) => notify(err.message, 'error'))}><Download className="h-4 w-4" />Descargar plantilla CSV</button>''',
    '''<button type="button" className={btn.secondary} onClick={() => descargarPlantilla().catch((err) => setError(err.message))}><Download className="h-4 w-4" />Descargar plantilla CSV</button>''')

# 6. Solo lectura para quien no puede editar
rep('''            <button type="button" className={btn.secondary} onClick={() => setImportOpen(true)}><Upload className="h-4 w-4" />Cargar Excel/CSV</button>''',
    '''            {puedeEditar && <button type="button" className={btn.secondary} onClick={() => setImportOpen(true)}><Upload className="h-4 w-4" />Cargar Excel/CSV</button>}''')
rep('''            <button type="button" className={btn.primary} onClick={abrirNuevo}><Plus className="h-4 w-4" />Nuevo cliente</button>''',
    '''            {puedeEditar && <button type="button" className={btn.primary} onClick={abrirNuevo}><Plus className="h-4 w-4" />Nuevo cliente</button>}''')
rep('''                  <th scope="col" className="sticky right-0''', '''                  {puedeEditar && <th scope="col" className="sticky right-0''')
rep('''font-semibold text-slate-600">Acciones</th>''', '''font-semibold text-slate-600">Acciones</th>}''')
rep('''                    <td className="sticky right-0 whitespace-nowrap''', '''                    {puedeEditar && <td className="sticky right-0 whitespace-nowrap''')
rep('''<Trash2 className="h-4 w-4" /></button>
                      </div>
                    </td>''', '''<Trash2 className="h-4 w-4" /></button>
                      </div>
                    </td>}''')
rep('<td colSpan={COLUMNAS.length + 2}', '<td colSpan={COLUMNAS.length + (puedeEditar ? 2 : 0)}')
rep('''<p className="mt-2 font-medium text-slate-700">{clientes.length ? 'Ningún cliente coincide con los filtros' : 'Aún no hay clientes'}</p>
                      <p className="mt-1 text-sm text-slate-500">{clientes.length ? 'Prueba con otra búsqueda o limpia los filtros.' : 'Crea uno nuevo o carga un archivo Excel/CSV.'}</p>''', '''<p className="mt-2 font-medium text-slate-700">{modo === 'cargando' ? 'Cargando clientes…' : clientes.length ? 'Ningún cliente coincide con los filtros' : 'Aún no hay clientes'}</p>
                      {modo !== 'cargando' && <p className="mt-1 text-sm text-slate-500">{clientes.length ? 'Prueba con otra búsqueda o limpia los filtros.' : puedeEditar ? 'Crea uno con «Nuevo cliente» o carga un archivo Excel/CSV.' : 'Cuando el equipo registre clientes aparecerán aquí.'}</p>}''')
rep('''        onSave={guardarCliente}
        onDelete={(c) => {''', '''        onSave={guardarCliente}
        onDelete={puedeEditar ? (c) => {''')
rep('''          setToDelete(c);
        }}''', '''          setToDelete(c);
        } : null}''')

# 7. Pie según el modo
rep('''          <p>Los datos se guardan en este navegador. Exporta a Excel para tener una copia de respaldo.</p>
          <button type="button" onClick={() => setConfirmReset(true)} className="inline-flex items-center gap-1 hover:text-slate-700"><RotateCcw className="h-3.5 w-3.5" />Restaurar datos de prueba</button>''', '''          <p className="inline-flex items-center gap-1.5">
            <span className={`h-2 w-2 rounded-full ${modo === 'compartido' ? 'bg-emerald-500' : 'bg-amber-500'}`} />
            {modo === 'compartido'
              ? `Lista compartida con el equipo: los cambios se ven al instante.${guardando ? ' Guardando…' : ''}${puedeEditar ? '' : ' Tienes acceso de solo lectura.'}`
              : modo === 'local'
                ? 'Datos guardados solo en este navegador. Exporta a Excel para tener una copia.'
                : 'Conectando…'}
          </p>
          {modo === 'local' && <button type="button" onClick={() => setConfirmReset(true)} className="inline-flex items-center gap-1 hover:text-slate-700"><RotateCcw className="h-3.5 w-3.5" />Restaurar datos de prueba</button>}''')

# 8. Montaje
rep('export default function DashboardCreditos()', 'function DashboardCreditos()')
s += "\nReactDOM.createRoot(document.getElementById('root')).render(<DashboardCreditos />);\n"
open(out, 'w', encoding='utf-8').write(s)
print('ok', out)
