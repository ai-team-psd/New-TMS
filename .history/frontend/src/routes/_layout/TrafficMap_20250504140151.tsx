import { createFileRoute } from '@tanstack/react-router'

export const Route = createFileRoute('/_layout/TrafficMap')({
  component: () => <div>Hello /_layout/TrafficMap!</div>
})