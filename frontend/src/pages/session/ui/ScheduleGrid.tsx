import {
  DndContext,
  KeyboardSensor,
  PointerSensor,
  pointerWithin,
  useDraggable,
  useDroppable,
  useSensor,
  useSensors,
  type DragEndEvent,
  type KeyboardCoordinateGetter,
} from '@dnd-kit/core'
import { useState, type CSSProperties, type PointerEventHandler } from 'react'
import type { Module } from '../../../entities/training'
import {
  GRID_ROWS,
  GRID_START,
  STEP,
  addDays,
  cellId,
  formatDayLong,
  formatTime,
  isOnGrid,
  isWeekend,
  lanes,
  minutesOf,
  mondayOf,
  moveBy,
  parseCellId,
  placeNew,
  stretchBy,
  timeOf,
  weekDays,
  weekLabel,
  type Placement,
  type ScheduleBlock,
  type TrainingSession,
} from '../../../entities/training-session'
import { ConfirmDialog } from '../../../shared/ui'

/** La hauteur d'une case d'une demi-heure, en pixels. */
const ROW = 28
const secondary = 'rounded-md border border-brand-100 px-3 py-1.5 text-sm font-medium text-brand-900 hover:bg-brand-50 disabled:opacity-50'
const SHORT_DAYS = ['dim.', 'lun.', 'mar.', 'mer.', 'jeu.', 'ven.', 'sam.']

type Drag =
  | { kind: 'module'; moduleId: string | null }
  | { kind: 'block'; block: ScheduleBlock }
  | { kind: 'stretch'; block: ScheduleBlock }

export type GridActions = {
  add: (placement: Placement, moduleId: string | null) => void
  update: (block: ScheduleBlock, placement: Placement) => void
  remove: (block: ScheduleBlock) => void
}

function trainerOf(module: Module): string {
  return module.trainer ? `${module.trainer.firstName} ${module.trainer.lastName}` : 'Formateur à désigner'
}

function shortDay(isoDate: string): string {
  const [year, month, day] = isoDate.split('-').map(Number)
  return `${SHORT_DAYS[new Date(Date.UTC(year, month - 1, day)).getUTCDay()]} ${day}/${String(month).padStart(2, '0')}`
}

/** La largeur d'une colonne de jour, mesurée au moment du geste, depuis
 *  l'élément qui l'a commencé. */
function columnWidth(target: EventTarget | null): number {
  const column = target instanceof Element ? target.closest('[data-schedule]')?.querySelector('[data-day-column]') : null
  return column?.getBoundingClientRect().width ?? 0
}

function hoursOf(block: Pick<ScheduleBlock, 'startsAt' | 'endsAt'>): string {
  return `${formatTime(block.startsAt)} à ${formatTime(block.endsAt)}`
}

/** Un module de la formation, ou « Sans module », à glisser sur la grille. Au
 *  clavier, on clique plutôt une case vide (décision 6). */
function PaletteItem({ id, moduleId, title, subtitle }: { id: string; moduleId: string | null; title: string; subtitle: string | null }) {
  const { setNodeRef, listeners, transform, isDragging } = useDraggable({ id, data: { kind: 'module', moduleId } satisfies Drag })
  // Le pointeur seulement : au clavier, une case vide se clique (décision 6).
  const onPointerDown = listeners?.onPointerDown as PointerEventHandler | undefined
  const style: CSSProperties = transform ? { transform: `translate(${transform.x}px, ${transform.y}px)` } : {}
  return (
    <li
      ref={setNodeRef}
      onPointerDown={onPointerDown}
      style={style}
      className={`relative cursor-grab touch-none select-none rounded-md border px-3 py-1.5 text-sm ${
        moduleId ? 'border-brand-100 bg-brand-50 text-brand-900' : 'border-dashed border-brand-100 bg-white text-brand-900'
      } ${isDragging ? 'z-50 shadow-lg' : ''}`}
    >
      <span className="font-medium">{title}</span>
      {subtitle && <span className="block text-xs text-brand-700">{subtitle}</span>}
    </li>
  )
}

function Cell({ day, start, open, canArrange, onPick }: { day: string; start: number; open: boolean; canArrange: boolean; onPick: () => void }) {
  const { setNodeRef, isOver } = useDroppable({ id: cellId(day, start), disabled: !open || !canArrange })
  const line = start % 60 === 0 ? 'border-t border-brand-100' : 'border-t border-dashed border-brand-50'
  return (
    <div ref={setNodeRef} style={{ height: ROW }} className={`${line} ${open ? '' : 'bg-gray-100'} ${isOver ? 'bg-brand-100' : ''}`}>
      {open && canArrange && (
        <button
          type="button"
          onClick={onPick}
          aria-label={`${formatDayLong(day)}, ${formatTime(timeOf(start))} : placer un horaire`}
          className="block h-full w-full hover:bg-brand-50 focus:bg-brand-50 focus:outline focus:outline-2 focus:outline-brand-600"
        />
      )}
    </div>
  )
}

function Block({
  block, lane, canArrange, onRemove,
}: { block: ScheduleBlock; lane: { lane: number; of: number }; canArrange: boolean; onRemove: () => void }) {
  const {
    setNodeRef: setMoveNode, listeners: moveListeners, attributes: moveAttributes, transform: moveTransform, isDragging: moving,
  } = useDraggable({ id: `block:${block.id}`, data: { kind: 'block', block } satisfies Drag, disabled: !canArrange })
  const {
    setNodeRef: setStretchNode, listeners: stretchListeners, attributes: stretchAttributes, transform: stretchTransform, isDragging: stretching,
  } = useDraggable({ id: `stretch:${block.id}`, data: { kind: 'stretch', block } satisfies Drag, disabled: !canArrange })
  const start = minutesOf(block.startsAt)
  const rows = (minutesOf(block.endsAt) - start) / STEP
  const extra = stretchTransform ? Math.round(stretchTransform.y / ROW) : 0
  const height = Math.max(1, rows + extra) * ROW
  const style: CSSProperties = {
    top: ((start - GRID_START) / STEP) * ROW,
    height,
    left: `calc(${(lane.lane * 100) / lane.of}% + 2px)`,
    width: `calc(${100 / lane.of}% - 4px)`,
    transform: moveTransform ? `translate(${moveTransform.x}px, ${moveTransform.y}px)` : undefined,
  }
  const title = block.moduleTitle ?? 'Sans module'
  const who = block.moduleTitle ? (block.trainerName ?? 'Formateur à désigner') : null
  return (
    <div
      ref={setMoveNode}
      style={style}
      className={`absolute overflow-hidden rounded-md border text-xs ${
        block.moduleTitle ? 'border-brand-600 bg-brand-100 text-brand-900' : 'border-dashed border-brand-600 bg-white text-brand-900'
      } ${moving || stretching ? 'z-40 shadow-lg' : 'z-10'}`}
    >
      <div
        {...(canArrange ? moveListeners : {})}
        {...(canArrange ? moveAttributes : {})}
        aria-label={`${title}${who ? `, ${who}` : ''}, ${formatDayLong(block.day)} de ${hoursOf(block)}${canArrange ? ' : déplacer' : ''}`}
        className={`h-full py-0.5 pl-1.5 ${canArrange ? 'pr-5' : 'pr-1.5'} ${canArrange ? 'cursor-grab touch-none select-none focus:outline focus:outline-2 focus:outline-brand-600' : ''}`}
      >
        {rows === 1 ? (
          // Une demi-heure : tout sur une ligne.
          <p className="truncate"><span className="font-semibold">{title}</span>{who && ` · ${who}`}</p>
        ) : (
          <>
            <p className="truncate font-semibold">{title}</p>
            {who && <p className="truncate">{who}</p>}
            <p className="truncate text-brand-700">{formatTime(block.startsAt)} – {formatTime(block.endsAt)}</p>
          </>
        )}
      </div>
      {canArrange && (
        <>
          <button
            type="button"
            onClick={onRemove}
            aria-label={`Retirer l'horaire du ${formatDayLong(block.day)} de ${hoursOf(block)}`}
            className="absolute right-0.5 top-0.5 rounded px-1 leading-none text-brand-700 hover:bg-brand-50"
          >
            ×
          </button>
          <div
            ref={setStretchNode}
            {...stretchListeners}
            {...stretchAttributes}
            aria-label={`Allonger ou raccourcir l'horaire du ${formatDayLong(block.day)} de ${hoursOf(block)}`}
            className="absolute inset-x-0 bottom-0 h-2 cursor-ns-resize touch-none bg-brand-600/30 hover:bg-brand-600/60 focus:bg-brand-600 focus:outline-none"
          />
        </>
      )}
    </div>
  )
}

/** La grille de l'horaire d'une session (US-035) : une semaine à la fois, de
 *  7 h à 17 h en demi-heures ; on y glisse les modules, on déplace et on étire
 *  les horaires, à la souris, au doigt ou au clavier (@dnd-kit). */
export function ScheduleGrid({
  session, blocks, modules, canArrange, actions,
}: { session: TrainingSession; blocks: readonly ScheduleBlock[]; modules: readonly Module[]; canArrange: boolean; actions: GridActions }) {
  const first = mondayOf(session.startsOn)
  const last = mondayOf(session.endsOn)
  const [monday, setMonday] = useState(first)
  const [weekendAsked, setWeekendAsked] = useState(false)
  const [picking, setPicking] = useState<{ day: string; start: number } | null>(null)
  const [choice, setChoice] = useState('')

  const onGrid = blocks.filter(isOnGrid)
  const weekendBusy = onGrid.some((b) => isWeekend(b.day) && mondayOf(b.day) === monday)
  const showWeekend = weekendAsked || weekendBusy
  const days = weekDays(monday, showWeekend)
  const open = (day: string) => day >= session.startsOn && day <= session.endsOn

  const byDay = new Map<string, ScheduleBlock[]>()
  for (const block of onGrid) byDay.set(block.day, [...(byDay.get(block.day) ?? []), block])

  // Au clavier, une flèche déplace d'une case : un jour, ou une demi-heure.
  const coordinateGetter: KeyboardCoordinateGetter = (event, { currentCoordinates }) => {
    const moves: Record<string, [number, number]> = {
      ArrowRight: [columnWidth(event.target), 0], ArrowLeft: [-columnWidth(event.target), 0], ArrowDown: [0, ROW], ArrowUp: [0, -ROW],
    }
    const step = moves[event.code]
    if (!step) return undefined
    event.preventDefault()
    return { x: currentCoordinates.x + step[0], y: currentCoordinates.y + step[1] }
  }
  const sensors = useSensors(
    useSensor(PointerSensor, { activationConstraint: { distance: 4 } }),
    useSensor(KeyboardSensor, { coordinateGetter }),
  )

  function onDragEnd({ active, over, delta, activatorEvent }: DragEndEvent) {
    const drag = active.data.current as Drag | undefined
    if (!drag) return
    if (drag.kind === 'module') {
      const cell = over ? parseCellId(String(over.id)) : null
      if (cell) actions.add(placeNew(cell.day, cell.start), drag.moduleId)
      return
    }
    const rows = Math.round(delta.y / ROW)
    if (drag.kind === 'stretch') {
      const placement = stretchBy(drag.block, rows)
      if (placement) actions.update(drag.block, placement)
      return
    }
    const width = columnWidth(activatorEvent.target)
    const placement = moveBy(drag.block, days, width ? Math.round(delta.x / width) : 0, rows)
    if (placement) actions.update(drag.block, placement)
  }

  const announce = (id: string | number) => {
    const text = String(id)
    if (text.startsWith('stretch:')) return 'Horaire pris par sa poignée : flèches haut et bas pour le raccourcir ou l’allonger.'
    if (text.startsWith('block:')) return 'Horaire pris : flèches pour le déplacer d’un jour ou d’une demi-heure.'
    return 'Module pris.'
  }

  return (
    <div>
      {canArrange && (
        <div className="mb-4">
          <p className="mb-2 text-sm text-brand-700">
            Glissez un module sur la grille, ou cliquez une case vide pour y placer un horaire. Un horaire se déplace en le glissant
            (au clavier : Espace, puis les flèches) et s’allonge par sa poignée du bas.
          </p>
        </div>
      )}
      <DndContext
        sensors={sensors}
        collisionDetection={pointerWithin}
        // La page ne défile que si le pointeur touche presque le bord de l'écran.
        autoScroll={{ threshold: { x: 0.05, y: 0.08 } }}
        onDragEnd={onDragEnd}
        accessibility={{
          screenReaderInstructions: {
            draggable: 'Espace ou Entrée pour prendre, les flèches pour déplacer, Espace ou Entrée pour poser, Échap pour annuler.',
          },
          announcements: {
            onDragStart: ({ active }) => announce(active.id),
            onDragOver: () => undefined,
            onDragEnd: () => 'Horaire posé.',
            onDragCancel: () => 'Annulé : l’horaire n’a pas bougé.',
          },
        }}
      >
        {canArrange && (
          <ul aria-label="Modules à glisser" className="mb-4 flex flex-wrap gap-2">
            {modules.filter((m) => !m.deletedAt).map((m) => (
              <PaletteItem key={m.id} id={`module:${m.id}`} moduleId={m.id} title={m.title} subtitle={trainerOf(m)} />
            ))}
            <PaletteItem id="module:none" moduleId={null} title="Sans module" subtitle={null} />
          </ul>
        )}

        <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
          <h3 className="text-sm font-semibold text-brand-900">{weekLabel(monday)}</h3>
          <div className="flex flex-wrap gap-2">
            <button type="button" className={secondary} disabled={monday <= first} onClick={() => setMonday(addDays(monday, -7))}>
              Semaine précédente
            </button>
            <button type="button" className={secondary} disabled={monday >= last} onClick={() => setMonday(addDays(monday, 7))}>
              Semaine suivante
            </button>
            {!weekendBusy && (
              <button type="button" className={secondary} onClick={() => setWeekendAsked(!weekendAsked)}>
                {showWeekend ? 'Masquer le week-end' : 'Afficher le week-end'}
              </button>
            )}
          </div>
        </div>

        <div className="overflow-x-auto rounded-md border border-brand-100">
          <div
            role="group"
            data-schedule
            aria-label={`Horaire, ${weekLabel(monday).toLowerCase()}`}
            className="grid min-w-[36rem]"
            style={{ gridTemplateColumns: `3.5rem repeat(${days.length}, minmax(6rem, 1fr))` }}
          >
            <div className="border-b border-brand-100" />
            {days.map((day) => (
              <div key={day} className={`border-b border-l border-brand-100 px-1 py-1 text-center text-xs font-semibold ${open(day) ? 'text-brand-900' : 'text-gray-400'}`}>
                {shortDay(day)}
              </div>
            ))}
            <div>
              {Array.from({ length: GRID_ROWS }, (_, i) => GRID_START + i * STEP).map((start) => (
                <div key={start} style={{ height: ROW }} className={`pr-1 text-right text-xs text-brand-700 ${start % 60 === 0 ? 'border-t border-brand-100' : ''}`}>
                  {start % 60 === 0 ? `${start / 60} h` : ''}
                </div>
              ))}
            </div>
            {days.map((day) => {
              const dayBlocks = byDay.get(day) ?? []
              const placed = lanes(dayBlocks)
              return (
                <div key={day} data-day-column className="relative border-l border-brand-100">
                  {Array.from({ length: GRID_ROWS }, (_, i) => GRID_START + i * STEP).map((start) => (
                    <Cell key={start} day={day} start={start} open={open(day)} canArrange={canArrange} onPick={() => { setChoice(''); setPicking({ day, start }) }} />
                  ))}
                  {dayBlocks.map((block) => (
                    <Block
                      key={block.id}
                      block={block}
                      lane={placed.get(block.id) ?? { lane: 0, of: 1 }}
                      canArrange={canArrange}
                      onRemove={() => actions.remove(block)}
                    />
                  ))}
                </div>
              )
            })}
          </div>
        </div>
      </DndContext>

      <ConfirmDialog
        open={picking !== null}
        title={picking ? `Placer un horaire le ${formatDayLong(picking.day)} à ${formatTime(timeOf(picking.start))}` : ''}
        confirmLabel="Placer"
        onConfirm={() => {
          if (picking) actions.add(placeNew(picking.day, picking.start), choice || null)
          setPicking(null)
        }}
        onCancel={() => setPicking(null)}
      >
        <fieldset>
          <legend className="mb-2">Une demi-heure ; on l’étire ensuite par sa poignée.</legend>
          {[...modules.filter((m) => !m.deletedAt).map((m) => ({ id: m.id, label: `${m.title} — ${trainerOf(m)}` })), { id: '', label: 'Sans module' }].map((option) => (
            <label key={option.id || 'none'} className="flex items-center gap-2 py-0.5">
              <input type="radio" name="module" checked={choice === option.id} onChange={() => setChoice(option.id)} />
              {option.label}
            </label>
          ))}
        </fieldset>
      </ConfirmDialog>
    </div>
  )
}
