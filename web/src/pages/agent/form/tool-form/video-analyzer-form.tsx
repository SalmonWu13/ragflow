import { NextLLMSelect } from '@/components/llm-select/next';
import { FormContainer } from '@/components/form-container';
import {
  Form,
  FormControl,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from '@/components/ui/form';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import { useTranslation } from 'react-i18next';
import { zodResolver } from '@hookform/resolvers/zod';
import { memo } from 'react';
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import { FormWrapper } from '../components/form-wrapper';
import { useValues } from './use-values';
import { useWatchFormChange } from './use-watch-change';

const FormSchema = z.object({
  llm_id: z.string().min(1, 'Please select a model'),
  prompt: z.string().min(1, 'Please enter a prompt'),
  max_retries: z.coerce.number().min(1).max(10),
  output_format: z.string(),
});

function VideoAnalyzerForm() {
  const { t } = useTranslation();
  const values = useValues();

  const form = useForm<z.infer<typeof FormSchema>>({
    resolver: zodResolver(FormSchema),
    defaultValues: values,
    mode: 'onChange',
  });

  useWatchFormChange(form);

  return (
    <Form {...form}>
      <FormWrapper>
        <FormContainer className="space-y-6">
          <FormField
            control={form.control}
            name="llm_id"
            render={({ field }) => (
              <FormItem>
                <FormLabel tooltip={t('chat.modelTip')}>
                  {t('chat.model')}
                </FormLabel>
                <FormControl>
                  <NextLLMSelect {...field} />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />

          <FormField
            control={form.control}
            name="prompt"
            render={({ field }) => (
              <FormItem>
                <FormLabel>{t('flow.prompt')}</FormLabel>
                <FormControl>
                  <Textarea
                    {...field}
                    placeholder={t('common.pleaseInput')}
                    rows={8}
                  />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />

          <FormField
            control={form.control}
            name="max_retries"
            render={({ field }) => (
              <FormItem>
                <FormLabel>{t('flow.maxRetries')}</FormLabel>
                <FormControl>
                  <Input {...field} type="number" min={1} max={10} />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />

          <FormField
            control={form.control}
            name="output_format"
            render={({ field }) => (
              <FormItem>
                <FormLabel>{t('flow.outputFormat')}</FormLabel>
                <FormControl>
                  <Input {...field} placeholder="text" />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />
        </FormContainer>
      </FormWrapper>
    </Form>
  );
}

export default memo(VideoAnalyzerForm);
