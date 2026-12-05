<script setup lang="ts">
import { computed, ref, useId, watch } from 'vue'

// An arm with 1, 2 or 3 joints, and the point of its joint angles on 1, 2 or 3 axes.
const props = withDefaults(defineProps<{ dof?: 1 | 2 | 3; theta1?: number; theta2?: number; theta3?: number }>(),
  { dof: 2, theta1: 45, theta2: -90, theta3: 60 })
const id = useId()
const given = () => [props.theta1, props.theta2, props.theta3].slice(0, props.dof)
const angles = ref(given())
watch(() => [props.dof, ...given()], () => { angles.value = given() })

const limits = [180, 150, 150]
const axisNames = ['x', 'y', 'z']
const lengths = computed(() => ({ 1: [190], 2: [122, 94], 3: [92, 72, 52] })[props.dof])

const arm = computed(() => {
  let x = 0
  let y = 0
  let direction = 0
  const marks: { reference: string; arc: string; label: { x: number; y: number }; angle: number }[] = []
  const joints = angles.value.map((angle, i) => {
    const joint = { x, y }
    // each angle is measured from the direction of the link before (joint 1: from the base)
    const at = (radius: number, a: number) => ({ x: joint.x + radius * Math.cos(a), y: joint.y - radius * Math.sin(a) })
    const turn = angle * Math.PI / 180
    const from = at(30, direction)
    const to = at(30, direction + turn)
    const end = at(52, direction)
    marks.push({
      reference: `M${joint.x} ${joint.y}L${end.x} ${end.y}`,
      arc: angle ? `M${from.x} ${from.y}A30 30 0 0 ${angle > 0 ? 0 : 1} ${to.x} ${to.y}` : '',
      label: at(54, direction + turn / 2),
      angle,
    })
    direction += turn
    x += Math.cos(direction) * lengths.value[i]!
    y -= Math.sin(direction) * lengths.value[i]!
    return joint
  })
  // the gripper sits at the tip, opening the way the last link points
  const hand = `translate(${x} ${y}) rotate(${-direction * 180 / Math.PI})`
  return { joints, marks, hand, d: `M${[...joints, { x, y }].map(p => `${p.x} ${p.y}`).join('L')}` }
})

// each joint angle as a number from -1 to 1 along its axis
const value = computed(() => [0, 1, 2].map(i => (angles.value[i] ?? 0) / limits[i]!))

/** Three axes drawn as in a textbook: y to the right, z up, x towards the viewer, down and left. */
function project(x: number, y: number, z: number) {
  return { x: 136 * (y - 0.55 * x), y: 136 * (0.45 * x - z) - 14 }
}
const line = (...points: [number, number, number][]) =>
  `M${points.map(p => project(...p)).map(p => `${p.x} ${p.y}`).join('L')}`
const corners = [-1, 1]
const box = corners.flatMap(a => corners.flatMap(b => [
  line([-1, a, b], [1, a, b]), line([a, -1, b], [a, 1, b]), line([a, b, -1], [a, b, 1]),
])).join('')
const floor = line([-1, -1, 0], [1, -1, 0], [1, 1, 0], [-1, 1, 0]) + 'Z'
const axes = line([-1.2, 0, 0], [1.35, 0, 0]) + line([0, -1.2, 0], [0, 1.25, 0]) + line([0, 0, -1.15], [0, 0, 1.25])
const tips = [project(1.5, 0, 0), project(0, 1.35, 0), project(0, 0, 1.38)]

const point = computed(() => {
  const [a, b, c] = value.value as [number, number, number]
  if (props.dof === 1) return { x: a * 200, y: 0 }
  if (props.dof === 2) return { x: a * 180, y: -b * 150 }
  return project(a, b, c)
})
const guides = computed(() => {
  const [a, b, c] = value.value as [number, number, number]
  if (props.dof === 1) return ''
  if (props.dof === 2) return `M${point.value.x} 0V${point.value.y}H0`
  return line([a, 0, 0], [a, b, 0], [0, b, 0]) + line([a, b, 0], [a, b, c]) + line([0, 0, 0], [a, b, 0])
})
</script>
<template>
  <figure class="arm-configuration" aria-label="腕の姿勢と座標上の点" @keydown.stop>
    <div class="sliders">
      <div v-for="(_, i) in angles" :key="i">
        <label :for="`${id}-${i}`">関節{{ i + 1 }} <output>{{ angles[i] }}°</output></label>
        <input :id="`${id}-${i}`" v-model.number="angles[i]" type="range" :min="-limits[i]!" :max="limits[i]" step="5" />
      </div>
    </div>
    <svg class="arm" viewBox="-250 -250 500 500" role="img" :aria-label="`関節の角度は${angles.join('度、')}度`">
      <path class="arm-base" d="M-70 0H70" />
      <path v-for="(m, i) in arm.marks" :key="`r${i}`" class="angle-reference" :d="m.reference" />
      <path class="arm-link" :d="arm.d" />
      <path v-for="(m, i) in arm.marks" :key="`a${i}`" class="angle-arc" :d="m.arc" />
      <path class="arm-gripper" :transform="arm.hand" d="M44 -25H8V25H44" />
      <circle v-for="(j, i) in arm.joints" :key="i" class="arm-joint" :cx="j.x" :cy="j.y" r="14" />
      <text v-for="(j, i) in arm.joints" :key="`n${i}`" class="joint-number" :x="j.x" :y="j.y + 6">{{ i + 1 }}</text>
      <text v-for="(m, i) in arm.marks" v-show="m.angle" :key="`v${i}`" class="angle-value" :x="m.label.x" :y="m.label.y + 9">{{ m.angle }}°</text>
    </svg>
    <svg class="space" viewBox="-260 -260 520 520" role="img" :aria-label="`${dof}本の軸の座標の上の1点`">
      <template v-if="dof === 1">
        <path class="space-axis main" d="M-225 0H225" />
        <path class="space-axis main" d="M-200 -16V16M0 -16V16M200 -16V16" />
        <text x="-200" y="58">-180°</text><text x="0" y="58">0°</text><text x="200" y="58">180°</text>
        <text x="215" y="-34">x</text>
      </template>
      <template v-else-if="dof === 2">
        <rect class="space-frame" x="-180" y="-150" width="360" height="300" />
        <path class="space-axis main" d="M-205 0H215M0 175V-185" />
        <text x="240" y="12">x</text><text x="0" y="-206">y</text>
      </template>
      <template v-else>
        <path class="space-floor" :d="floor" />
        <path class="space-box" :d="box" />
        <path class="space-axis main" :d="axes" />
        <text v-for="(t, i) in tips" :key="i" :x="t.x" :y="t.y + 10">{{ axisNames[i] }}</text>
      </template>
      <path v-if="guides" class="space-guide" :d="guides" />
      <circle class="space-point" :cx="point.x" :cy="point.y" r="15" />
      <text class="coordinate" x="0" :y="dof === 1 ? 140 : 248">（{{ angles.join(', ') }}）</text>
    </svg>
  </figure>
</template>
