import { useEffect, useState } from 'react'
import type { components } from '../../HexletCalendar.Contracts/generated/schema'
import { getBookings } from '../../HexletCalendar.Contracts/generated/sdk/sdk.gen'
import './apiClient'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { moscowCalendarDate, moscowDateLabel, moscowTime } from './moscowTime'

type Bookings = components['schemas']['Bookings']
type Booking = components['schemas']['Booking']
type TypeFilter = { id: number, name: string } | 'all'

function bookingState(booking: Booking, now: number) {
  if (Date.parse(booking.endAt) <= now) return 'Завершено'
  if (Date.parse(booking.startAt) <= now) return 'Идёт'
  return 'Предстоит'
}

function typeOptions(bookings: Booking[], filter: TypeFilter) {
  const options: { id: number, name: string }[] = []
  const seen = new Set<number>()
  for (const booking of bookings) {
    if (seen.has(booking.eventTypeId)) continue
    seen.add(booking.eventTypeId)
    options.push({ id: booking.eventTypeId, name: booking.eventTypeName })
  }
  if (filter !== 'all' && !seen.has(filter.id)) options.push(filter)
  return options
}

export default function BookingsScreen() {
  const [bookings, setBookings] = useState<Bookings | null>(null)
  const [failed, setFailed] = useState(false)
  const [attempt, setAttempt] = useState(0)
  const [serverOffset, setServerOffset] = useState(0)
  const [now, setNow] = useState(0)
  const [typeFilter, setTypeFilter] = useState<TypeFilter>('all')

  useEffect(() => {
    const controller = new AbortController()
    void getBookings({ signal: controller.signal, throwOnError: true, parseAs: 'json' })
      .then(({ data }) => {
        const body = data as Bookings
        if (!controller.signal.aborted) {
          const receivedNow = Date.parse(body.serverNow)
          setServerOffset(receivedNow - Date.now())
          setNow(receivedNow)
          setBookings(body)
        }
      })
      .catch(() => { if (!controller.signal.aborted) setFailed(true) })
    return () => controller.abort()
  }, [attempt])

  useEffect(() => {
    if (!bookings) return
    const responseDate = moscowCalendarDate(Date.parse(bookings.serverNow))
    const timer = window.setInterval(() => {
      const current = Date.now() + serverOffset
      setNow(current)
      if (moscowCalendarDate(current) !== responseDate) {
        setBookings(null)
        setAttempt(value => value + 1)
      }
    }, 1_000)
    return () => window.clearInterval(timer)
  }, [bookings, serverOffset])

  if (failed) return <div className="space-y-3">
    <p role="alert">Не удалось загрузить бронирования</p>
    <Button onClick={() => { setFailed(false); setBookings(null); setAttempt(value => value + 1) }}>Повторить</Button>
  </div>
  if (!bookings) return <p role="status">Загрузка бронирований…</p>

  const options = typeOptions(bookings.items, typeFilter)
  const visibleBookings = typeFilter === 'all'
    ? bookings.items
    : bookings.items.filter(booking => booking.eventTypeId === typeFilter.id)

  return <div className="space-y-6">
    <p>Московское время, UTC+3</p>
    <div className="space-y-2">
      <label htmlFor="booking-type-filter">Тип события</label>
      <select
        id="booking-type-filter"
        className="w-full max-w-xs rounded-md border bg-background px-3 py-2"
        value={typeFilter === 'all' ? 'all' : String(typeFilter.id)}
        onChange={event => {
          if (event.target.value === 'all') {
            setTypeFilter('all')
            return
          }
          const id = Number(event.target.value)
          const option = options.find(item => item.id === id)
          if (option) setTypeFilter(option)
        }}
      >
        <option value="all">Все типы</option>
        {options.map(option => <option key={option.id} value={String(option.id)}>{option.name}</option>)}
      </select>
    </div>
    {visibleBookings.length === 0
      ? <p>{typeFilter === 'all' ? 'Бронирований пока нет' : 'Бронирований этого типа нет'}</p>
      : <ul aria-label="Бронирования" className="grid gap-4">
      {visibleBookings.map(booking => {
        const state = bookingState(booking, now)
        const future = state === 'Предстоит'
        return <li key={booking.id} aria-label={future ? 'Предстоящее бронирование' : undefined}>
          <Card className={future ? 'bg-accent ring-2 ring-primary' : undefined}>
            <CardHeader><CardTitle>{booking.eventTypeName}</CardTitle></CardHeader>
            <CardContent className="grid gap-2 sm:grid-cols-2">
              <p>{moscowDateLabel(booking.startAt)}</p>
              <p>{moscowTime(booking.startAt)}–{moscowTime(booking.endAt)}</p>
              <p>{booking.guestName}</p>
              <a className="underline" href={`mailto:${booking.guestEmail}`}>{booking.guestEmail}</a>
              <p className="font-semibold">{state}</p>
            </CardContent>
          </Card>
        </li>
      })}
    </ul>}
  </div>
}
