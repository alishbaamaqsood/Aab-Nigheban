import axios from "axios";
import { USE_MOCK, API_BASE } from "./config";
import * as mock from "./mock/endpoints";

const client = axios.create({ baseURL: API_BASE, timeout: 20000 });
async function request(method, path, data, sample) {
  if (USE_MOCK) {
    await new Promise((resolve) => setTimeout(resolve, 300));
    return sample();
  }
  const response = await client.request({ method, url: path, data });
  return response.data;
}
export const getDefaultScenario = () =>
  request("get", "/scenario/default", null, mock.defaultScenario);
export const postScenario = (body) => request("post", "/scenario", body, () => mock.scenario(body));
export const getScenarioErrors = () =>
  request("get", "/scenario/error-table", null, mock.scenarioErrors);
export const getRealData = () =>
  request("get", "/real-data?include_readings=true", null, mock.realData);
export const getForecast = (at) =>
  request("get", `/forecast?at=${encodeURIComponent(at)}`, null, () => mock.forecast(at));
export const getModels = () => request("get", "/forecast/models", null, mock.models);
export const getIntegration = () => request("get", "/integrate/simulated", null, mock.integration);
export const getRootSummary = () => request("get", "/root/simulated", null, mock.rootSummary);
export const postRoot = (body) => request("post", "/root", body, () => mock.root(body));
export const getInterpolatedLevel = (at, method = "lagrange", n = 4) =>
  request(
    "get",
    `/interpolate/level?at=${encodeURIComponent(at)}&method=${method}&n_points=${n}`,
    null,
    () => mock.interpolateLevel(at, method, n),
  );
export const postInterpolate = (body) =>
  request("post", "/interpolate", body, () => mock.interpolate(body));
export const getInterpolationErrors = () =>
  request("get", "/interpolate/error-tables", null, mock.interpolationErrors);
