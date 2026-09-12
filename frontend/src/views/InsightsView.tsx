import { useQuery } from '@tanstack/react-query';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import {
  Activity,
  BarChart3,
  CheckCircle2,
  Gauge,
  Leaf,
  Timer,
  TrendingUp,
  Wallet,
} from 'lucide-react';

import { api } from '../api/client';
import {
  Card,
  EmptyState,
  ErrorNotice,
  Spinner,
  StatTile,
} from '../components/common';
import { formatDuration } from '../lib/format';

const CHART_TOOLTIP_STYLE = {
  background: '#0f172a',
  border: '1px solid #1e293b',
  borderRadius: 8,
  color: '#e2e8f0',
} as const;

/**
 * Research and operational analytics.
 *
 * The research section is backed by the reproducible SUMO experiment:
 * 5 scenarios × 5 seeds × 5 controllers = 125 controller runs.
 */
export function InsightsView({
  intersectionId,
}: {
  intersectionId: string;
}) {
  const summary = useQuery({
    queryKey: ['analytics', 'summary'],
    queryFn: () => api.analyticsSummary('current'),
    refetchInterval: 15_000,
  });

  const forecast = useQuery({
    queryKey: ['forecast', intersectionId],
    queryFn: () => api.forecast(intersectionId),
    refetchInterval: 30_000,
  });

  const impact = useQuery({
    queryKey: ['impact', intersectionId],
    queryFn: () => api.impact(intersectionId),
    refetchInterval: 30_000,
  });

  const cumulative = useQuery({
    queryKey: ['impact', intersectionId, 'cumulative'],
    queryFn: () => api.cumulativeImpact(intersectionId),
    refetchInterval: 60_000,
  });

  const research = useQuery({
    queryKey: ['research', 'controller-comparison'],
    queryFn: () => api.researchControllerComparison(),
    refetchInterval: 60_000,
  });

  const laneDistribution =
    summary.data?.recent_traffic?.lane_distribution_percent
      ? Object.entries(
          summary.data.recent_traffic.lane_distribution_percent,
        )
          .filter(([lane]) => lane !== 'unknown')
          .map(([lane, percent]) => ({ lane, percent }))
      : [];

  const forecastSeries =
    forecast.data?.points.map((point) => ({
      horizon: `+${point.horizon_minutes}m`,
      expected: point.expected_vehicles,
      lower: point.lower_bound,
      upper: point.upper_bound,
    })) ?? [];

  const controllerChartData =
    research.data?.controllers.map((controller) => ({
      name: controller.controller,
      waiting: controller.waiting_time,
      travel: controller.travel_time,
      queue: controller.maximum_queue,
      completion: controller.completion_rate,
      speed: controller.average_speed,
      throughput: controller.throughput,
      stops: controller.total_stops,
    })) ?? [];

  const scenarioWaitingData =
    research.data?.scenarios.map((scenario) => ({
      scenario: scenario.scenario,
      'Fixed-Time': scenario.fixed_time_waiting,
      'Rule-Based': scenario.rule_based_waiting,
      'Decision Tree': scenario.decision_tree_waiting,
      'Random Forest': scenario.random_forest_waiting,
      XGBoost: scenario.xgboost_waiting,
    })) ?? [];

  const scenarioQueueData =
    research.data?.scenarios.map((scenario) => ({
      scenario: scenario.scenario,
      'Fixed-Time': scenario.fixed_time_queue,
      'Rule-Based': scenario.rule_based_queue,
      'Decision Tree': scenario.decision_tree_queue,
      'Random Forest': scenario.random_forest_queue,
      XGBoost: scenario.xgboost_queue,
    })) ?? [];

  return (
    <div className="space-y-6">
      {/* ================================================================== */}
      {/* Research experiment                                                */}
      {/* ================================================================== */}
      <Card title="Research experiment: controller comparison">
        {research.isLoading && (
          <Spinner label="Loading research results…" />
        )}

        {research.isError && (
          <ErrorNotice message="Could not load the research experiment results." />
        )}

        {research.data && (
          <div className="space-y-6">
            {/* Experiment summary */}
            <div>
              <p className="mb-3 text-sm text-slate-400">
                {research.data.experiment.name} evaluated five signal-control
                strategies in SUMO under varying traffic conditions.
              </p>

              <div className="grid grid-cols-2 gap-3 md:grid-cols-3 lg:grid-cols-6">
                <ResearchStat
                  label="Controller runs"
                  value={research.data.experiment.controller_runs}
                />
                <ResearchStat
                  label="Scenarios"
                  value={research.data.experiment.scenarios}
                />
                <ResearchStat
                  label="Seeds / scenario"
                  value={research.data.experiment.seeds_per_scenario}
                />
                <ResearchStat
                  label="Dataset observations"
                  value={research.data.experiment.dataset_observations}
                />
                <ResearchStat
                  label="Candidate evaluations"
                  value={research.data.experiment.candidate_evaluations}
                />
                <ResearchStat
                  label="SUMO horizon"
                  value={`${research.data.experiment.horizon_seconds}s`}
                />
              </div>
            </div>

            {/* Controller performance table */}
            <div>
              <div className="mb-3 flex items-center gap-2">
                <BarChart3 size={16} className="text-sky-400" />
                <h3 className="text-sm font-semibold text-slate-200">
                  Five-controller performance
                </h3>
              </div>

              <div className="overflow-x-auto rounded-lg border border-slate-800">
                <table className="min-w-full text-xs">
                  <thead className="bg-slate-900">
                    <tr className="text-left text-slate-400">
                      <th className="px-3 py-3 font-medium">Controller</th>
                      <th className="px-3 py-3 text-right font-medium">
                        Completion
                      </th>
                      <th className="px-3 py-3 text-right font-medium">
                        Wait (s)
                      </th>
                      <th className="px-3 py-3 text-right font-medium">
                        Travel (s)
                      </th>
                      <th className="px-3 py-3 text-right font-medium">
                        Max queue
                      </th>
                      <th className="px-3 py-3 text-right font-medium">
                        Speed (m/s)
                      </th>
                      <th className="px-3 py-3 text-right font-medium">
                        Throughput
                      </th>
                      <th className="px-3 py-3 text-right font-medium">
                        Stops
                      </th>
                    </tr>
                  </thead>

                  <tbody>
                    {research.data.controllers.map((controller) => (
                      <tr
                        key={controller.key}
                        className="border-t border-slate-800"
                      >
                        <td className="px-3 py-3 font-medium text-slate-200">
                          {controller.controller}
                        </td>

                        <td className="px-3 py-3 text-right tabular-nums text-slate-300">
                          {controller.completion_rate.toFixed(2)}%
                        </td>

                        <td className="px-3 py-3 text-right tabular-nums text-slate-300">
                          {controller.waiting_time.toFixed(2)}
                        </td>

                        <td className="px-3 py-3 text-right tabular-nums text-slate-300">
                          {controller.travel_time.toFixed(2)}
                        </td>

                        <td className="px-3 py-3 text-right tabular-nums text-slate-300">
                          {controller.maximum_queue.toFixed(2)}
                        </td>

                        <td className="px-3 py-3 text-right tabular-nums text-slate-300">
                          {controller.average_speed.toFixed(2)}
                        </td>

                        <td className="px-3 py-3 text-right tabular-nums text-slate-300">
                          {controller.throughput.toFixed(2)}
                        </td>

                        <td className="px-3 py-3 text-right tabular-nums text-slate-300">
                          {controller.total_stops.toFixed(2)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <p className="mt-2 text-xs text-slate-500">
                Lower is better for waiting time, travel time, maximum queue,
                and stops. Higher is better for completion rate, speed, and
                throughput.
              </p>
            </div>

            {/* Controller charts */}
            <div className="grid gap-6 lg:grid-cols-2">
              <div>
                <h3 className="mb-3 text-sm font-semibold text-slate-200">
                  Average waiting time
                </h3>

                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={controllerChartData}>
                      <CartesianGrid
                        strokeDasharray="3 3"
                        stroke="#1e293b"
                      />
                      <XAxis
                        dataKey="name"
                        stroke="#64748b"
                        fontSize={10}
                        interval={0}
                        angle={-15}
                        textAnchor="end"
                        height={55}
                      />
                      <YAxis stroke="#64748b" fontSize={12} />
                      <Tooltip
                        contentStyle={CHART_TOOLTIP_STYLE}
                        formatter={(value) =>
                          typeof value === 'number'
                            ? [`${value.toFixed(2)} s`, 'Waiting time']
                            : ['—', 'Waiting time']
                        }
                      />
                      <Bar
                        dataKey="waiting"
                        name="Waiting time"
                        fill="#38bdf8"
                        radius={[4, 4, 0, 0]}
                      />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div>
                <h3 className="mb-3 text-sm font-semibold text-slate-200">
                  Maximum queue
                </h3>

                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={controllerChartData}>
                      <CartesianGrid
                        strokeDasharray="3 3"
                        stroke="#1e293b"
                      />
                      <XAxis
                        dataKey="name"
                        stroke="#64748b"
                        fontSize={10}
                        interval={0}
                        angle={-15}
                        textAnchor="end"
                        height={55}
                      />
                      <YAxis stroke="#64748b" fontSize={12} />
                      <Tooltip
                        contentStyle={CHART_TOOLTIP_STYLE}
                        formatter={(value) =>
                          typeof value === 'number'
                            ? [value.toFixed(2), 'Maximum queue']
                            : ['—', 'Maximum queue']
                        }
                      />
                      <Bar
                        dataKey="queue"
                        name="Maximum queue"
                        fill="#f59e0b"
                        radius={[4, 4, 0, 0]}
                      />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>

            {/* ML prediction performance */}
            <div>
              <div className="mb-3 flex items-center gap-2">
                <Gauge size={16} className="text-emerald-400" />
                <h3 className="text-sm font-semibold text-slate-200">
                  ML green-time prediction performance
                </h3>
              </div>

              <div className="overflow-x-auto rounded-lg border border-slate-800">
                <table className="min-w-full text-xs">
                  <thead className="bg-slate-900">
                    <tr className="text-left text-slate-400">
                      <th className="px-3 py-3 font-medium">Model</th>
                      <th className="px-3 py-3 text-right font-medium">
                        MAE
                      </th>
                      <th className="px-3 py-3 text-right font-medium">
                        RMSE
                      </th>
                      <th className="px-3 py-3 text-right font-medium">
                        R²
                      </th>
                    </tr>
                  </thead>

                  <tbody>
                    {research.data.ml_prediction.map((model) => (
                      <tr
                        key={model.model}
                        className="border-t border-slate-800"
                      >
                        <td className="px-3 py-3 font-medium text-slate-200">
                          {model.model}
                        </td>
                        <td className="px-3 py-3 text-right tabular-nums text-slate-300">
                          {model.mae.toFixed(4)}
                        </td>
                        <td className="px-3 py-3 text-right tabular-nums text-slate-300">
                          {model.rmse.toFixed(4)}
                        </td>
                        <td className="px-3 py-3 text-right tabular-nums text-slate-300">
                          {model.r2.toFixed(4)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <p className="mt-2 text-xs text-slate-500">
                Prediction metrics use grouped five-fold cross-validation,
                keeping scenario-seed groups together between training and
                testing.
              </p>
            </div>

            {/* Scenario comparison */}
            <div className="grid gap-6 lg:grid-cols-2">
              <div>
                <h3 className="mb-3 text-sm font-semibold text-slate-200">
                  Waiting time under varying traffic conditions
                </h3>

                <div className="h-72">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={scenarioWaitingData}>
                      <CartesianGrid
                        strokeDasharray="3 3"
                        stroke="#1e293b"
                      />
                      <XAxis
                        dataKey="scenario"
                        stroke="#64748b"
                        fontSize={10}
                      />
                      <YAxis stroke="#64748b" fontSize={12} />
                      <Tooltip contentStyle={CHART_TOOLTIP_STYLE} />
                      <Legend wrapperStyle={{ fontSize: 11 }} />

                      <Bar
                        dataKey="Fixed-Time"
                        fill="#64748b"
                        radius={[3, 3, 0, 0]}
                      />
                      <Bar
                        dataKey="Rule-Based"
                        fill="#a78bfa"
                        radius={[3, 3, 0, 0]}
                      />
                      <Bar
                        dataKey="Decision Tree"
                        fill="#38bdf8"
                        radius={[3, 3, 0, 0]}
                      />
                      <Bar
                        dataKey="Random Forest"
                        fill="#34d399"
                        radius={[3, 3, 0, 0]}
                      />
                      <Bar
                        dataKey="XGBoost"
                        fill="#f59e0b"
                        radius={[3, 3, 0, 0]}
                      />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div>
                <h3 className="mb-3 text-sm font-semibold text-slate-200">
                  Maximum queue under varying traffic conditions
                </h3>

                <div className="h-72">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={scenarioQueueData}>
                      <CartesianGrid
                        strokeDasharray="3 3"
                        stroke="#1e293b"
                      />
                      <XAxis
                        dataKey="scenario"
                        stroke="#64748b"
                        fontSize={10}
                      />
                      <YAxis stroke="#64748b" fontSize={12} />
                      <Tooltip contentStyle={CHART_TOOLTIP_STYLE} />
                      <Legend wrapperStyle={{ fontSize: 11 }} />

                      <Bar
                        dataKey="Fixed-Time"
                        fill="#64748b"
                        radius={[3, 3, 0, 0]}
                      />
                      <Bar
                        dataKey="Rule-Based"
                        fill="#a78bfa"
                        radius={[3, 3, 0, 0]}
                      />
                      <Bar
                        dataKey="Decision Tree"
                        fill="#38bdf8"
                        radius={[3, 3, 0, 0]}
                      />
                      <Bar
                        dataKey="Random Forest"
                        fill="#34d399"
                        radius={[3, 3, 0, 0]}
                      />
                      <Bar
                        dataKey="XGBoost"
                        fill="#f59e0b"
                        radius={[3, 3, 0, 0]}
                      />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>

            {/* Statistical tests */}
            <div>
              <div className="mb-3 flex items-center gap-2">
                <Activity size={16} className="text-amber-400" />
                <h3 className="text-sm font-semibold text-slate-200">
                  Statistical significance
                </h3>
              </div>

              <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
                {research.data.friedman_tests.map((test) => (
                  <div
                    key={test.metric}
                    className="rounded-lg border border-slate-800 bg-slate-950/50 p-3"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-xs text-slate-400">
                        {test.metric}
                      </span>

                      <CheckCircle2
                        size={14}
                        className={
                          test.p_value < 0.05
                            ? 'text-emerald-400'
                            : 'text-slate-500'
                        }
                      />
                    </div>

                    <div className="mt-2 font-mono text-sm text-slate-200">
                      p = {formatPValue(test.p_value)}
                    </div>

                    <div className="mt-1 text-[11px] text-slate-500">
                      {test.p_value < 0.05
                        ? 'Statistically significant'
                        : 'Not statistically significant'}
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="rounded-lg border border-sky-500/20 bg-sky-500/5 p-3 text-xs text-slate-400">
              <strong className="text-sky-400">Research interpretation:</strong>{' '}
              adaptive and ML-based controllers substantially reduce waiting
              and travel time compared with the fixed-time baseline. The
              Decision Tree produced the strongest overall closed-loop ML
              controller result in this experiment, while Random Forest
              achieved the best cross-validated prediction accuracy. The
              rule-based controller produced the lowest maximum queue.
            </div>
          </div>
        )}
      </Card>

      {/* ================================================================== */}
      {/* Existing operational impact                                        */}
      {/* ================================================================== */}
      <Card title="Modelled impact versus a fixed-time plan">
        {impact.isLoading && (
          <Spinner label="Estimating impact…" />
        )}

        {impact.isError && (
          <ErrorNotice message="Could not load the impact estimate." />
        )}

        {impact.data && (
          <>
            <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
              <StatTile
                label="Delay saved"
                value={formatDuration(
                  Math.max(0, impact.data.delay_saved_seconds),
                )}
                hint={`${impact.data.delay_reduction_percent.toFixed(
                  1,
                )}% less delay`}
                tone={
                  impact.data.delay_saved_seconds > 0
                    ? 'positive'
                    : 'warning'
                }
              />

              <StatTile
                label="Fuel saved"
                value={impact.data.fuel_litres_saved.toFixed(2)}
                unit="L"
                tone="positive"
              />

              <StatTile
                label="CO₂ avoided"
                value={impact.data.co2_kg_avoided.toFixed(2)}
                unit="kg"
                tone="positive"
              />

              <StatTile
                label="Value of time"
                value={impact.data.economic_value_saved.toFixed(2)}
                unit={impact.data.currency}
                tone="positive"
              />
            </div>

            <details className="mt-4 rounded-lg border border-slate-800 bg-slate-950/50 p-3">
              <summary className="cursor-pointer text-xs font-medium text-slate-400">
                Assumptions behind these figures
              </summary>

              <dl className="mt-3 grid gap-2 text-xs sm:grid-cols-2">
                {Object.entries(impact.data.assumptions).map(
                  ([key, value]) => (
                    <div key={key} className="flex gap-2">
                      <dt className="shrink-0 text-slate-500">
                        {key.replaceAll('_', ' ')}:
                      </dt>
                      <dd className="text-slate-300">
                        {String(value)}
                      </dd>
                    </div>
                  ),
                )}
              </dl>
            </details>
          </>
        )}
      </Card>

      {/* ================================================================== */}
      {/* Annual projection                                                   */}
      {/* ================================================================== */}
      {cumulative.data?.projection?.available && (
        <Card title="Annual projection">
          <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
            <StatTile
              label="Delay saved / year"
              value={String(
                cumulative.data.projection
                  .annual_delay_saved_hours ?? '—',
              )}
              unit="h"
            />

            <StatTile
              label="Fuel / year"
              value={String(
                cumulative.data.projection
                  .annual_fuel_litres_saved ?? '—',
              )}
              unit="L"
            />

            <StatTile
              label="CO₂ / year"
              value={String(
                cumulative.data.projection
                  .annual_co2_tonnes_avoided ?? '—',
              )}
              unit="t"
            />

            <StatTile
              label="Value / year"
              value={String(
                cumulative.data.projection
                  .annual_economic_value_saved ?? '—',
              )}
            />
          </div>

          <p className="mt-3 text-xs text-amber-400/80">
            {String(
              cumulative.data.projection.caveat ?? '',
            )}
          </p>
        </Card>
      )}

      {/* ================================================================== */}
      {/* Forecast                                                            */}
      {/* ================================================================== */}
      <Card title="Short-term demand forecast">
        {forecast.isLoading && (
          <Spinner label="Building forecast…" />
        )}

        {forecast.data &&
          forecast.data.points.length === 0 && (
            <EmptyState
              message={
                forecast.data.notes ??
                'Not enough history to forecast yet.'
              }
            />
          )}

        {forecast.data &&
          forecast.data.points.length > 0 && (
            <>
              <div className="mb-3 flex items-center gap-3 text-xs text-slate-400">
                <span className="badge bg-slate-800 text-slate-300">
                  <TrendingUp size={12} />{' '}
                  {forecast.data.method}
                </span>

                <span>
                  confidence{' '}
                  <span
                    className={
                      forecast.data.confidence > 0.6
                        ? 'text-green-400'
                        : forecast.data.confidence > 0.3
                          ? 'text-amber-400'
                          : 'text-red-400'
                    }
                  >
                    {(
                      forecast.data.confidence * 100
                    ).toFixed(0)}
                    %
                  </span>
                </span>

                <span>
                  {forecast.data.observations_used}{' '}
                  observations
                </span>
              </div>

              <div className="h-64">
                <ResponsiveContainer
                  width="100%"
                  height="100%"
                >
                  <AreaChart data={forecastSeries}>
                    <CartesianGrid
                      strokeDasharray="3 3"
                      stroke="#1e293b"
                    />
                    <XAxis
                      dataKey="horizon"
                      stroke="#64748b"
                      fontSize={12}
                    />
                    <YAxis
                      stroke="#64748b"
                      fontSize={12}
                    />
                    <Tooltip
                      contentStyle={CHART_TOOLTIP_STYLE}
                    />
                    <Legend
                      wrapperStyle={{ fontSize: 12 }}
                    />

                    <Area
                      type="monotone"
                      dataKey="upper"
                      name="Upper bound"
                      stroke="#334155"
                      fill="#1e293b"
                      fillOpacity={0.6}
                    />

                    <Area
                      type="monotone"
                      dataKey="lower"
                      name="Lower bound"
                      stroke="#334155"
                      fill="#0f172a"
                      fillOpacity={1}
                    />

                    <Line
                      type="monotone"
                      dataKey="expected"
                      name="Expected vehicles"
                      stroke="#38bdf8"
                      strokeWidth={2}
                      dot={{ r: 3 }}
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>

              <p className="mt-2 text-xs text-slate-500">
                The shaded band is a 95% prediction interval;
                it widens with the horizon.
              </p>
            </>
          )}
      </Card>

      {/* ================================================================== */}
      {/* Existing analytics                                                  */}
      {/* ================================================================== */}
      <div className="grid gap-6 lg:grid-cols-2">
        <Card title="Approach distribution">
          {laneDistribution.length === 0 ? (
            <EmptyState message="Run a detection to populate the distribution." />
          ) : (
            <div className="h-56">
              <ResponsiveContainer
                width="100%"
                height="100%"
              >
                <BarChart
                  data={laneDistribution}
                  layout="vertical"
                >
                  <CartesianGrid
                    strokeDasharray="3 3"
                    stroke="#1e293b"
                  />
                  <XAxis
                    type="number"
                    stroke="#64748b"
                    fontSize={12}
                    unit="%"
                  />
                  <YAxis
                    dataKey="lane"
                    type="category"
                    stroke="#64748b"
                    fontSize={12}
                    width={60}
                  />
                  <Tooltip
                    contentStyle={CHART_TOOLTIP_STYLE}
                  />
                  <Bar
                    dataKey="percent"
                    fill="#34d399"
                    radius={[0, 4, 4, 0]}
                  />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </Card>

        <Card title="Pipeline">
          {summary.isLoading && <Spinner />}

          {summary.data && (
            <dl className="space-y-3 text-sm">
              <Row
                icon={<Timer size={14} />}
                label="Mean inference"
                value={`${(
                  (summary.data.pipeline_health
                    ?.average_processing_seconds ?? 0) *
                  1000
                ).toFixed(0)} ms`}
              />

              <Row
                icon={<TrendingUp size={14} />}
                label="Mean confidence"
                value={`${(
                  (summary.data.pipeline_health
                    ?.average_confidence ?? 0) * 100
                ).toFixed(0)}%`}
              />

              <Row
                icon={<Leaf size={14} />}
                label="Detections recorded"
                value={String(
                  summary.data.detection_count,
                )}
              />

              <Row
                icon={<Wallet size={14} />}
                label="Persistence"
                value={
                  summary.data.persistence_enabled
                    ? 'Enabled'
                    : 'In-memory only'
                }
              />

              {summary.data.traffic_flow && (
                <Row
                  icon={<TrendingUp size={14} />}
                  label="Demand trend"
                  value={`${summary.data.traffic_flow.trend} (${
                    summary.data.traffic_flow
                      .change_percent > 0
                      ? '+'
                      : ''
                  }${
                    summary.data.traffic_flow
                      .change_percent
                  }%)`}
                />
              )}
            </dl>
          )}
        </Card>
      </div>
    </div>
  );
}

/* ========================================================================== */
/* Research helper components                                                  */
/* ========================================================================== */

function ResearchStat({
  label,
  value,
}: {
  label: string;
  value: number | string;
}) {
  return (
    <div className="rounded-lg border border-slate-800 bg-slate-950/50 p-3">
      <div className="mb-1 text-[11px] text-slate-500">
        {label}
      </div>

      <div className="text-lg font-semibold tabular-nums text-slate-100">
        {typeof value === 'number'
          ? value.toLocaleString()
          : value}
      </div>
    </div>
  );
}

function formatPValue(value: number): string {
  if (value === 0) {
    return '< 0.001';
  }

  if (value < 0.001) {
    return value.toExponential(2);
  }

  return value.toFixed(4);
}

function Row({
  icon,
  label,
  value,
}: {
  icon: React.ReactNode;
  label: string;
  value: string;
}) {
  return (
    <div className="flex items-center justify-between border-b border-slate-800 pb-2 last:border-0">
      <dt className="flex items-center gap-2 text-slate-400">
        {icon}
        {label}
      </dt>

      <dd className="font-medium tabular-nums text-slate-200">
        {value}
      </dd>
    </div>
  );
}