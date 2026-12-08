import { createFileRoute, Link, useNavigate } from '@tanstack/react-router';
import { useQuery } from '@tanstack/react-query';
import { Controller, useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { useState } from 'react';
import { toast } from 'sonner';
import { RiArrowLeftLine } from '@remixicon/react';

import { counselingPackagesQueryOptions, useCreateSlotMutation } from '@/lib/queries';
import { getApiErrorMessage } from '@/lib/api';
import { DateTimePicker } from '@/components/datetime-picker';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Label } from '@/components/ui/label';
import { Alert, AlertDescription } from '@/components/ui/alert';

export const Route = createFileRoute('/_authenticated/counseling/new')({ component: NewSlotPage });

const schema = z.object({
  package_id: z.coerce.number().int().positive('Select a counselling package'),
  start_time: z.string().min(1, 'Start time is required'),
  end_time: z.string().min(1, 'End time is required'),
  session_mode: z.enum(['online', 'offline']),
  payment_flow: z.enum(['approval_first', 'payment_first']),
  meeting_url: z.string().url('Enter a valid meeting URL').optional().or(z.literal('')),
  venue_address: z.string().max(500).optional(),
}).superRefine((data, ctx) => {
  const start = new Date(data.start_time); const end = new Date(data.end_time);
  if (Number.isNaN(start.getTime())) ctx.addIssue({ code: 'custom', message: 'Invalid start time', path: ['start_time'] });
  if (Number.isNaN(end.getTime())) ctx.addIssue({ code: 'custom', message: 'Invalid end time', path: ['end_time'] });
  if (start.getTime() <= Date.now()) ctx.addIssue({ code: 'custom', message: 'Start time must be in the future', path: ['start_time'] });
  if (end.getTime() <= start.getTime()) ctx.addIssue({ code: 'custom', message: 'End time must be after start time', path: ['end_time'] });
  if (data.session_mode === 'online' && !data.meeting_url) ctx.addIssue({ code: 'custom', message: 'Meeting URL is required for online sessions', path: ['meeting_url'] });
  if (data.session_mode === 'offline' && !data.venue_address?.trim()) ctx.addIssue({ code: 'custom', message: 'Venue address is required for offline sessions', path: ['venue_address'] });
});
type FormData = z.infer<typeof schema>;

function NewSlotPage() {
  const navigate = useNavigate(); const [rootError, setRootError] = useState('');
  const packages = useQuery(counselingPackagesQueryOptions()); const createSlot = useCreateSlotMutation();
  const { control, register, watch, handleSubmit, setError, formState: { errors, isSubmitting } } = useForm<z.input<typeof schema>, unknown, FormData>({
    resolver: zodResolver(schema), defaultValues: { package_id: 0, start_time: '', end_time: '', session_mode: 'online', payment_flow: 'approval_first', meeting_url: '', venue_address: '' },
  });
  const mode = watch('session_mode');
  const selectedPackage = packages.data?.find(item => item.id === Number(watch('package_id')));
  async function onSubmit(values: FormData) {
    setRootError('');

    if (!selectedPackage) {
      setError('package_id', {
        type: 'validate',
        message: 'Please select an available counselling package.',
      });
      return;
    }

    const actualDuration =
      (new Date(values.end_time).getTime() -
        new Date(values.start_time).getTime()) /
      60000;

    if (actualDuration !== selectedPackage.duration_minutes) {
      setError('end_time', {
        type: 'validate',
        message: `The selected package requires exactly ${selectedPackage.duration_minutes} minutes.`,
      });
      return;
    }

    try {
      await createSlot.mutateAsync({ package_id: values.package_id, start_time: new Date(values.start_time).toISOString(), end_time: new Date(values.end_time).toISOString(), session_mode: values.session_mode, payment_flow: values.payment_flow, meeting_url: values.session_mode === 'online' ? values.meeting_url : undefined, venue_address: values.session_mode === 'offline' ? values.venue_address : undefined });
      toast.success('Counselling slot published'); await navigate({ to: '/counseling' });
    } catch (err) { setRootError(getApiErrorMessage(err)); }
  }
  return <div className="px-4 py-5 sm:px-8 sm:py-6 max-w-3xl mx-auto">
    <div className="flex items-center gap-3 mb-6"><Button variant="ghost" size="icon" className="h-8 w-8 shrink-0" asChild><Link to="/counseling"><RiArrowLeftLine className="h-4 w-4" /></Link></Button><h1 className="text-xl font-semibold text-foreground">Publish Counselling Slot</h1></div>
    <Card><CardHeader><CardTitle>Open a slot for booking</CardTitle><CardDescription>Choose an Admin-defined package. Duration and fee are controlled by Admin.</CardDescription></CardHeader>
      <CardContent><form onSubmit={handleSubmit(onSubmit)} noValidate className="space-y-5">
        {rootError && <Alert variant="destructive"><AlertDescription>{rootError}</AlertDescription></Alert>}
        <div className="space-y-1.5"><Label htmlFor="package_id">Counselling package</Label><select id="package_id" {...register('package_id')} disabled={packages.isLoading || !packages.data?.length} className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm"><option value={0}>Select a package</option>{packages.data?.map(item => <option key={item.id} value={item.id}>{item.name} · {item.duration_minutes} min · {Number(item.price) === 0 ? 'Free' : `${item.currency} ${item.price}`}</option>)}</select>{errors.package_id && <p className="text-sm text-destructive">{errors.package_id.message}</p>}{selectedPackage && <p className="text-sm text-muted-foreground">Duration: {selectedPackage.duration_minutes} minutes · Fee: {Number(selectedPackage.price) === 0 ? 'Free' : `${selectedPackage.currency} ${selectedPackage.price}`}</p>}{packages.isError && <p className="text-sm text-destructive">Could not load counselling packages. Please refresh or contact Admin.</p>}</div>
        <div className="space-y-1.5"><Label>Session mode</Label><select {...register('session_mode')} className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm"><option value="online">Online</option><option value="offline">Offline</option></select></div>
        <div className="space-y-1.5">
          <Label htmlFor="payment_flow">Payment flow</Label>
          <select id="payment_flow" {...register('payment_flow')} className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm">
            <option value="approval_first">Approval first — student pays after instructor approval</option>
            <option value="payment_first">Payment first — student pays before instructor approval</option>
          </select>
          <p className="text-xs text-muted-foreground">This setting is saved with the slot and copied to each booking.</p>
        </div>
        
        {mode === 'online' ? <div className="space-y-1.5"><Label htmlFor="meeting_url">Meeting URL</Label><input id="meeting_url" {...register('meeting_url')} placeholder="https://meet.google.com/..." className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm" />{errors.meeting_url && <p className="text-sm text-destructive">{errors.meeting_url.message}</p>}</div> : <div className="space-y-1.5"><Label htmlFor="venue_address">Venue address</Label><input id="venue_address" {...register('venue_address')} placeholder="Counselling venue address" className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm" />{errors.venue_address && <p className="text-sm text-destructive">{errors.venue_address.message}</p>}</div>}
        <div className="space-y-1.5"><Label htmlFor="start_time">Start time</Label><Controller name="start_time" control={control} render={({ field }) => <DateTimePicker value={field.value} onChange={field.onChange} error={!!errors.start_time} disabled={date => date < new Date(new Date().toDateString())} />} />{errors.start_time && <p className="text-sm text-destructive">{errors.start_time.message}</p>}</div>
        <div className="space-y-1.5"><Label htmlFor="end_time">End time</Label><Controller name="end_time" control={control} render={({ field }) => <DateTimePicker value={field.value} onChange={field.onChange} error={!!errors.end_time} disabled={date => date < new Date(new Date().toDateString())} />}/>{errors.end_time && <p className="text-sm text-destructive">{errors.end_time.message}</p>}<p className="text-xs text-muted-foreground">End time must match the selected package duration.</p></div>
        <div className="flex justify-end gap-3 pt-2"><Button type="button" variant="outline" asChild><Link to="/counseling">Cancel</Link></Button><Button type="submit" disabled={isSubmitting || packages.isLoading || !packages.data?.length}>{isSubmitting ? 'Publishing…' : 'Publish slot'}</Button></div>
      </form></CardContent></Card>
  </div>;
}

