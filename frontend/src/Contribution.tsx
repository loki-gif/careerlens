import { BarChart, Bar, XAxis, YAxis } from "recharts";
import type { S } from "./api";
export default function Contribution({ r }: { r: S["RequirementScore"] }) {
  return (
    <BarChart
      accessibilityLayer={false}
      aria-hidden
      width={150}
      height={16}
      layout="vertical"
      data={[
        {
          known: r.weighted_lower,
          range: r.weighted_upper - r.weighted_lower,
        },
      ]}
    >
      <XAxis hide type="number" domain={[0, r.weight]} />
      <YAxis hide type="category" />
      <Bar
        dataKey="known"
        stackId="x"
        fill="#08776f"
        isAnimationActive={false}
      />
      <Bar
        dataKey="range"
        stackId="x"
        fill="#97caca"
        isAnimationActive={false}
      />
    </BarChart>
  );
}
