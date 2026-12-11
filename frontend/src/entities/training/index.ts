export {
  addDomain,
  addModule,
  addSubdomain,
  assignTrainer,
  createTraining,
  fetchDomains,
  fetchModules,
  fetchMyModules,
  fetchTraining,
  fetchTrainers,
  fetchTrainings,
  renameDomain,
  renameSubdomain,
  updateModule,
  updateTraining,
} from './api/trainings'
export {
  addTemplateBlock,
  fetchScheduleTemplate,
  removeTemplateBlock,
  updateTemplateBlock,
  type TemplateBlockInput,
} from './api/scheduleTemplate'
export { TEMPLATE_DAYS, TEMPLATE_PAGE, type TemplateBlock } from './model/scheduleTemplate'
export { groupTrainings, trainingOptions, type DomainGroup, type SubdomainGroup } from './lib/groupTrainings'
export {
  DESCRIPTION_MAX,
  TITLE_MAX,
  trainerLabel,
  trainerName,
  type Domain,
  type Module,
  type ModuleInput,
  type MyDocument,
  type MyModule,
  type MyTraining,
  type Subdomain,
  type Trainer,
  type Training,
  type TrainingInput,
} from './model/training'
export { TrainingFields } from './ui/TrainingFields'
