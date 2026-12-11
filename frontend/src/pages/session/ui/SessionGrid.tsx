import { useState } from 'react'
import type { Module } from '../../../entities/training'
import {
  addDays,
  formatDayLong,
  isOnGrid,
  isWeekend,
  mondayOf,
  weekDays,
  weekLabel,
  type ScheduleBlock,
  type TrainingSession,
} from '../../../entities/training-session'
import { ScheduleGrid, type GridActions } from '../../../widgets/schedule-grid'

const secondary = 'rounded-md border border-brand-100 px-3 py-1.5 text-sm font-medium text-brand-900 hover:bg-brand-50 disabled:opacity-50'
const SHORT_DAYS = ['dim.', 'lun.', 'mar.', 'mer.', 'jeu.', 'ven.', 'sam.']

function shortDay(isoDate: string): string {
  const [year, month, day] = isoDate.split('-').map(Number)
  return `${SHORT_DAYS[new Date(Date.UTC(year, month - 1, day)).getUTCDay()]} ${day}/${String(month).padStart(2, '0')}`
}

/** La grille de l'horaire d'une session (US-035) : une semaine à la fois, le
 *  week-end sur demande ou dès qu'il a un horaire. */
export function SessionGrid({
  session, blocks, modules, canArrange, actions,
}: {
  session: TrainingSession
  blocks: readonly ScheduleBlock[]
  modules: readonly Module[]
  canArrange: boolean
  actions: GridActions<ScheduleBlock>
}) {
  const first = mondayOf(session.startsOn)
  const last = mondayOf(session.endsOn)
  const [monday, setMonday] = useState(first)
  const [weekendAsked, setWeekendAsked] = useState(false)

  const weekendBusy = blocks.filter(isOnGrid).some((b) => isWeekend(b.day) && mondayOf(b.day) === monday)
  const showWeekend = weekendAsked || weekendBusy
  const columns = weekDays(monday, showWeekend).map((day) => ({
    key: day, label: shortDay(day), longLabel: formatDayLong(day), open: day >= session.startsOn && day <= session.endsOn,
  }))

  return (
    <ScheduleGrid
      label={`Horaire, ${weekLabel(monday).toLowerCase()}`}
      heading={weekLabel(monday)}
      columns={columns}
      blocks={blocks}
      modules={modules}
      canArrange={canArrange}
      actions={actions}
      toolbar={
        <>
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
        </>
      }
    />
  )
}
