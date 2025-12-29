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
import { initialVideoAnalyzerValues } from '../../constant';
import { useFormValues } from '../../hooks/use-form-values';
import { useWatchFormChange } from '../../hooks/use-watch-form-change';
import { INextOperatorForm } from '../../interface';
import { buildOutputList } from '../../utils/build-output-list';
import { FormWrapper } from '../components/form-wrapper';
import { Output } from '../components/output';

const FormSchema = z.object({
  llm_id: z.string().min(1, 'Please select a model'),
  video_url: z.string().min(1, 'Please enter a video URL'),
  prompt: z.string().min(1, 'Please enter a prompt'),
  max_retries: z.coerce.number().min(1).max(10),
  output_format: z.string(),
});

const outputList = buildOutputList(initialVideoAnalyzerValues.outputs);

function VideoAnalyzerForm({ node }: INextOperatorForm) {
  const { t } = useTranslation();
  const defaultValues = useFormValues(initialVideoAnalyzerValues, node);

  const form = useForm<z.infer<typeof FormSchema>>({
    defaultValues,
    resolver: zodResolver(FormSchema),
  });

  useWatchFormChange(node?.id, form);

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
            name="video_url"
            render={({ field }) => (
              <FormItem>
                <FormLabel>{t('flow.videoUrl', 'Video URL')}</FormLabel>
                <FormControl>
                  <Input
                    {...field}
                    placeholder="https://example.com/video.mp4"
                  />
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
                <FormLabel>{t('flow.maxRetries', 'Max Retries')}</FormLabel>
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
                <FormLabel>{t('flow.outputFormat', 'Output Format')}</FormLabel>
                <FormControl>
                  <Input {...field} placeholder="text" />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />
        </FormContainer>
      </FormWrapper>
      <div className="p-5">
        <Output list={outputList}></Output>
      </div>
    </Form>
  );
}

export default memo(VideoAnalyzerForm);
