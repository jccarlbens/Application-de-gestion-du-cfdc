import { apiDelete, apiGet, apiPostJson, apiPut } from '../../../shared/api'
import type { TemplateBlock } from '../model/scheduleTemplate'

type TemplateBlockDto = {
  id: string
  training_id: string
  day_number: number
  starts_at: string
  ends_at: string
  module_id: string | null
  module_title: string | null
  trainer_name: string | null
}

const toBlock = (d: TemplateBlockDto): TemplateBlock => ({
  id: d.id, trainingId: d.training_id, dayNumber: d.day_number, startsAt: d.starts_at, endsAt: d.ends_at,
  moduleId: d.module_id, moduleTitle: d.module_title, trainerName: d.trainer_name,
})

export type TemplateBlockInput = { dayNumber: number; startsAt: string; endsAt: string; moduleId: string | null }

const body = (input: TemplateBlockInput) => ({
  day_number: input.dayNumber, starts_at: input.startsAt, ends_at: input.endsAt, module_id: input.moduleId || null,
})

export async function fetchScheduleTemplate(trainingId: string): Promise<TemplateBlock[]> {
  return (await apiGet<TemplateBlockDto[]>(`/trainings/${encodeURIComponent(trainingId)}/schedule-template`)).map(toBlock)
}

export async function addTemplateBlock(trainingId: string, input: TemplateBlockInput): Promise<TemplateBlock> {
  return toBlock(await apiPostJson<TemplateBlockDto>(`/trainings/${trainingId}/schedule-template`, body(input)))
}

export async function updateTemplateBlock(blockId: string, input: TemplateBlockInput): Promise<TemplateBlock> {
  return toBlock(await apiPut<TemplateBlockDto>(`/schedule-template-blocks/${blockId}`, body(input)))
}

export async function removeTemplateBlock(blockId: string): Promise<void> {
  await apiDelete(`/schedule-template-blocks/${blockId}`)
}
