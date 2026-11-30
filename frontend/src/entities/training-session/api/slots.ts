import { apiDelete, apiGet, apiPostJson, apiPut } from '../../../shared/api'
import type { SessionSlot, SlotWarning, TrainerSlot } from '../model/slot'

type SlotDto = {
  id: string
  session_id: string
  day: string
  starts_at: string
  ends_at: string
  module_id: string | null
  module_title: string | null
  trainer_name: string | null
}
type WarningDto = {
  session_id: string
  training_title: string
  session_label: string | null
  day: string
  starts_at: string
  ends_at: string
  same_session: boolean
}
type ResultDto = { slots: SlotDto[]; warnings: WarningDto[] }

const toSlot = (d: SlotDto): SessionSlot => ({
  id: d.id, sessionId: d.session_id, day: d.day, startsAt: d.starts_at, endsAt: d.ends_at,
  moduleId: d.module_id, moduleTitle: d.module_title, trainerName: d.trainer_name,
})
const toWarning = (d: WarningDto): SlotWarning => ({
  sessionId: d.session_id, trainingTitle: d.training_title, sessionLabel: d.session_label, day: d.day,
  startsAt: d.starts_at, endsAt: d.ends_at, sameSession: d.same_session,
})
const toResult = (d: ResultDto) => ({ slots: d.slots.map(toSlot), warnings: d.warnings.map(toWarning) })

export type SlotInput = { day: string; until: string; weekdaysOnly: boolean; startsAt: string; endsAt: string; moduleId: string }

export async function fetchSessionSlots(sessionId: string): Promise<SessionSlot[]> {
  return (await apiGet<SlotDto[]>(`/training-sessions/${encodeURIComponent(sessionId)}/slots`)).map(toSlot)
}

export async function addSessionSlots(sessionId: string, input: SlotInput) {
  return toResult(
    await apiPostJson<ResultDto>(`/training-sessions/${sessionId}/slots`, {
      day: input.day || null,
      until: input.until || null,
      weekdays_only: input.weekdaysOnly,
      starts_at: input.startsAt || null,
      ends_at: input.endsAt || null,
      module_id: input.moduleId || null,
    }),
  )
}

export async function updateSessionSlot(slotId: string, input: Omit<SlotInput, 'until' | 'weekdaysOnly'>) {
  return toResult(
    await apiPut<ResultDto>(`/session-slots/${slotId}`, {
      day: input.day || null,
      starts_at: input.startsAt || null,
      ends_at: input.endsAt || null,
      module_id: input.moduleId || null,
    }),
  )
}

export async function removeSessionSlot(slotId: string): Promise<void> {
  await apiDelete(`/session-slots/${slotId}`)
}

type TrainerSlotDto = {
  id: string
  module_id: string
  training_title: string
  session_label: string | null
  day: string
  starts_at: string
  ends_at: string
}

/** Les créneaux des 30 prochains jours du formateur connecté (US-017). */
export async function fetchMySlots(): Promise<TrainerSlot[]> {
  return (await apiGet<TrainerSlotDto[]>('/me/slots')).map((d) => ({
    id: d.id, moduleId: d.module_id, trainingTitle: d.training_title, sessionLabel: d.session_label,
    day: d.day, startsAt: d.starts_at, endsAt: d.ends_at,
  }))
}
