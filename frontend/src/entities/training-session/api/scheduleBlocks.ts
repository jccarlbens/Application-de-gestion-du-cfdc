import { apiDelete, apiGet, apiPostJson, apiPut } from '../../../shared/api'
import type { ScheduleBlock, ScheduleWarning, TrainerScheduleBlock } from '../model/scheduleBlock'

type BlockDto = {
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
type ResultDto = { blocks: BlockDto[]; warnings: WarningDto[] }

const toBlock = (d: BlockDto): ScheduleBlock => ({
  id: d.id, sessionId: d.session_id, day: d.day, startsAt: d.starts_at, endsAt: d.ends_at,
  moduleId: d.module_id, moduleTitle: d.module_title, trainerName: d.trainer_name,
})
const toWarning = (d: WarningDto): ScheduleWarning => ({
  sessionId: d.session_id, trainingTitle: d.training_title, sessionLabel: d.session_label, day: d.day,
  startsAt: d.starts_at, endsAt: d.ends_at, sameSession: d.same_session,
})
const toResult = (d: ResultDto) => ({ blocks: d.blocks.map(toBlock), warnings: d.warnings.map(toWarning) })

export type ScheduleBlockInput = { day: string; startsAt: string; endsAt: string; moduleId: string | null }

export async function fetchScheduleBlocks(sessionId: string): Promise<ScheduleBlock[]> {
  return (await apiGet<BlockDto[]>(`/training-sessions/${encodeURIComponent(sessionId)}/schedule-blocks`)).map(toBlock)
}

export async function addScheduleBlock(sessionId: string, input: ScheduleBlockInput) {
  return toResult(
    await apiPostJson<ResultDto>(`/training-sessions/${sessionId}/schedule-blocks`, {
      day: input.day || null,
      starts_at: input.startsAt || null,
      ends_at: input.endsAt || null,
      module_id: input.moduleId || null,
    }),
  )
}

export async function updateScheduleBlock(blockId: string, input: ScheduleBlockInput) {
  return toResult(
    await apiPut<ResultDto>(`/schedule-blocks/${blockId}`, {
      day: input.day || null,
      starts_at: input.startsAt || null,
      ends_at: input.endsAt || null,
      module_id: input.moduleId || null,
    }),
  )
}

export async function removeScheduleBlock(blockId: string): Promise<void> {
  await apiDelete(`/schedule-blocks/${blockId}`)
}

type TrainerScheduleBlockDto = {
  id: string
  module_id: string
  training_title: string
  session_label: string | null
  day: string
  starts_at: string
  ends_at: string
}

/** Les horaires des 30 prochains jours du formateur connecté (US-017). */
export async function fetchMyScheduleBlocks(): Promise<TrainerScheduleBlock[]> {
  return (await apiGet<TrainerScheduleBlockDto[]>('/me/schedule-blocks')).map((d) => ({
    id: d.id, moduleId: d.module_id, trainingTitle: d.training_title, sessionLabel: d.session_label,
    day: d.day, startsAt: d.starts_at, endsAt: d.ends_at,
  }))
}
