import { useState } from 'react'
import { format } from 'date-fns'
import { RiCalendarLine } from '@remixicon/react'

import { cn } from '@/lib/utils'
import { Button } from '@/components/ui/button'
import { Calendar } from '@/components/ui/calendar'
import { Input } from '@/components/ui/input'
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover'

interface Props {
  value: string
  onChange: (isoString: string) => void
  error?: boolean
  placeholder?: string
  disabled?: (date: Date) => boolean
}

function parseValue(value: string): { date: Date | undefined; time: string } {
  if (!value) return { date: undefined, time: '09:00' }
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return { date: undefined, time: '09:00' }
  return { date, time: format(date, 'HH:mm') }
}

function combine(date: Date, time: string): Date {
  const [hours, minutes] = time.split(':').map(Number)
  const combined = new Date(date)
  combined.setHours(hours || 0, minutes || 0, 0, 0)
  return combined
}

export function DateTimePicker({ value, onChange, error, placeholder = 'Pick a date and time', disabled }: Props) {
  const [open, setOpen] = useState(false)
  const { date: selectedDate, time } = parseValue(value)

  function handleSelectDate(date: Date | undefined) {
    if (!date) return
    onChange(combine(date, time).toISOString())
  }

  function handleTimeChange(e: React.ChangeEvent<HTMLInputElement>) {
    const nextTime = e.target.value
    if (!nextTime) return
    onChange(combine(selectedDate ?? new Date(), nextTime).toISOString())
  }

  return (
    <Popover open={open} onOpenChange={setOpen}>
      <PopoverTrigger asChild>
        <Button
          type="button"
          variant="outline"
          aria-invalid={error}
          className={cn(
            'w-full justify-start gap-2 font-normal',
            !selectedDate && 'text-muted-foreground',
            error && 'border-destructive',
          )}
        >
          <RiCalendarLine className="h-4 w-4 shrink-0" />
          {selectedDate ? format(combine(selectedDate, time), "MMM d, yyyy 'at' h:mm a") : placeholder}
        </Button>
      </PopoverTrigger>

      <PopoverContent className="w-auto p-0" align="start">
        <Calendar
          mode="single"
          selected={selectedDate}
          onSelect={handleSelectDate}
          disabled={disabled}
          autoFocus
        />
        <div className="flex items-center gap-2 border-t border-border p-3">
          <Input
            type="time"
            value={time}
            onChange={handleTimeChange}
            className="h-9"
          />
        </div>
      </PopoverContent>
    </Popover>
  )
}
