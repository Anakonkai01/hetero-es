import type { Experiment } from '../types/experiment';
import { apiDelete, apiGet, apiPost } from './client';

export function getExperiments(): Promise<Experiment[]> {
  return apiGet<Experiment[]>('/api/v1/experiments');
}

export function getExperiment(experimentId: string): Promise<Experiment> {
  return apiGet<Experiment>(`/api/v1/experiments/${experimentId}`);
}

export function requestExperimentCancel(experimentId: string): Promise<Experiment> {
  return apiPost<Experiment>(`/api/v1/experiments/${experimentId}/cancel`);
}

export const archiveExperiment = (experimentId: string) => apiDelete(`/api/v1/experiments/${experimentId}`);
export const submitExperiment = (experimentId: string) =>
  apiPost<Experiment>(`/api/v1/experiments/${experimentId}/submit`);
