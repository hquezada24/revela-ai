import { z } from "zod";

// Must match backend/app/core/uploads.py (MAX_UPLOAD_BYTES, UPLOAD_CONTENT_TYPES)
export const MAX_FILE_SIZE = 5 * 1024 * 1024; // 5MB
export const ACCEPTED_IMAGE_TYPES = ["image/jpeg", "image/png", "image/webp"] as const;

export const PromptSchema = z.object({
  style: z.enum(["studio", "executive", "creative", "cinematic"]),
  aspect: z.enum(["1:1", "3:4", "4:5", "9:16", "16:9", "4:3", "21:9"]),
  count: z.number().int().default(1),
  prompt: z.string().nullish(),
  quality: z.enum(["standard", "hd"]).default("standard"),
});

export type Prompt = z.infer<typeof PromptSchema>;

export const JobOutputSchema = z
  .object({
    images: z.array(z.string()).optional(),
  })
  .loose();

export const JobReadSchema = z.object({
  id: z.int(),
  status: z.enum(["queued", "processing", "completed", "failed"]),
  progress: z.int().nullish(),
  tool: z.enum(["portrait"]),
  output: JobOutputSchema.nullish(),
  error_message: z.string().nullish(),
  started_at: z.string().nullish(),
  completed_at: z.string().nullish(),
  created_at: z.string(),
  updated_at: z.string(),
});

export type JobRead = z.infer<typeof JobReadSchema>;

export const PortraitCreateSchema = z.object({
  input_data: PromptSchema,
  tool: z.enum(["portrait"]),
  input_image_keys: z.array(z.string()).min(1),
  // "I have the right to use this photo" (components/services/ImageRightsConsent)
  image_rights_confirmed: z.literal(true),
});

export type PortraitCreate = z.infer<typeof PortraitCreateSchema>;

export const PresignedURLSchema = z.object({
  object_key: z.string(),
  upload_url: z.string(),
});

export type PresignedURL = z.infer<typeof PresignedURLSchema>;

export const GetPresignedURLSchema = z.object({
  filename: z.string(),
  content_type: z.enum(ACCEPTED_IMAGE_TYPES, {
    error: "Use a JPG, PNG or WebP image.",
  }),
  // Exact size in bytes: signed into the upload URL, so R2 rejects any other
  content_length: z
    .number()
    .int()
    .positive()
    .max(MAX_FILE_SIZE, { error: "The image must be 5MB or smaller." }),
});

export function presignRequestFor(file: File) {
  return GetPresignedURLSchema.safeParse({
    filename: file.name,
    content_type: file.type,
    content_length: file.size,
  });
}

export type GetPresignedURL = z.infer<typeof GetPresignedURLSchema>;
