"use client";

import { useEffect, useState } from "react";
import { Camera, Crop, Images, Wand2 } from "lucide-react";
import C from "@/styles/colors";
import { FONT_UI } from "@/styles/fonts";
import ServiceLayout from "@/components/services/ServiceLayout";
import ServiceHeader from "@/components/services/ServiceHeader";
import UploadCard from "@/components/services/UploadCard";
import OptionCard from "@/components/services/OptionCard";
import AdvancedSettings from "@/components/services/AdvancedSettings";
import GenerateButton from "@/components/services/GenerateButton";
import ResultCard from "@/components/services/ResultCard";
import {
  PromptSchema,
  Prompt,
  GetPresignedURL,
  GetPresignedURLSchema,
  PresignedURL,
} from "@/schemas/portraits.schema";
import { z } from "zod";
import useGeneratePortrait from "@/hooks/useGeneratePortrait";
import useJob from "@/hooks/useJob";
import usePresignedURL from "@/hooks/usePresignedURL";
import useUploadToR2 from "@/hooks/useUploadToR2";
import useAuth from "@/hooks/useAuth";
import LoginDialog from "@/components/auth/LoginDialog";

type PortraitStyle = "studio" | "executive" | "creative" | "cinematic";
type Aspect = "1:1" | "3:4" | "4:5";
type Count = 1 | 2 | 3;
type PortraitDraft = Partial<z.infer<typeof PromptSchema>>;

const STYLE_OPTIONS: { id: PortraitStyle; label: string; badge?: string }[] = [
  { id: "studio", label: "Studio Natural", badge: "Best" },
  { id: "executive", label: "Executive Clean" },
  { id: "creative", label: "Creative Editorial" },
  { id: "cinematic", label: "Cinematic Contrast" },
];

const ASPECT_OPTIONS: { id: Aspect; label: string }[] = [
  { id: "3:4", label: "3:4 Portrait" },
  { id: "4:5", label: "4:5 Feed" },
  { id: "1:1", label: "1:1 Square" },
];

const COUNT_OPTIONS: { id: Count; label: string }[] = [
  { id: 1, label: "1 image" },
  { id: 2, label: "2 images" },
  { id: 3, label: "3 images" },
];

const EXAMPLES = [
  {
    id: "ex-1",
    url: "https://images.unsplash.com/photo-1544005313-94ddf0286df2?w=900&h=900&fit=crop&auto=format",
    label: "Clean studio headshot",
  },
  {
    id: "ex-2",
    url: "https://images.unsplash.com/photo-1545996124-0501ebae84d0?w=900&h=900&fit=crop&auto=format",
    label: "Soft editorial light",
  },
  {
    id: "ex-3",
    url: "https://images.unsplash.com/photo-1548142813-c348350df52b?w=900&h=900&fit=crop&auto=format",
    label: "Cinematic tones",
  },
  {
    id: "ex-4",
    url: "https://images.unsplash.com/photo-1524503033411-f6e7a82adfe8?w=900&h=900&fit=crop&auto=format",
    label: "Executive polish",
  },
];

export default function PortraitsServicePage() {
  const [loginOpen, setLoginOpen] = useState(false);
  const { user } = useAuth();
  const [isGenerating, setIsGenerating] = useState(false);
  const [progress, setProgress] = useState(0);
  const [fileInfo, setFileInfo] = useState<GetPresignedURL>({
    filename: "",
    content_type: "",
  });
  const [resultUrl, setResultUrl] = useState<string | undefined>(undefined);
  const [beforePreviewUrl, setBeforePreviewUrl] = useState<string | undefined>(
    undefined,
  );
  const {
    mutateAsync: generatePortrait,
    error,
    isError,
  } = useGeneratePortrait();
  const [input, setInput] = useState<PortraitDraft>({});
  const [file, setFile] = useState<File>();
  const [jobId, setJobId] = useState<number | null>(null);
  const { data: job } = useJob(jobId);
  const { mutateAsync: getPresignedURL } = usePresignedURL();
  const { mutateAsync: uploadToR2 } = useUploadToR2();
  const canGenerate =
    PromptSchema.safeParse(input).success && file !== undefined;

  useEffect(() => {
    if (!file) {
      setBeforePreviewUrl(undefined);
      return;
    }
    if (file) {
      setFileInfo({
        filename: file.name,
        content_type: file.type,
      });
    }
    const url = URL.createObjectURL(file);
    setBeforePreviewUrl(url);
    return () => URL.revokeObjectURL(url);
  }, [file]);

  const generate = async (fileInfo: GetPresignedURL, data: Prompt) => {
    console.log("[Frontend:generate] 🚀 Iniciando flujo de generación");
    console.log("[Frontend:generate] 📋 Input data:", data);
    console.log("[Frontend:generate] 📁 File info:", fileInfo);

    try {
      if (!canGenerate) {
        console.warn("[Frontend:generate] ⚠️ canGenerate=false, abortando");
        return;
      }
      setIsGenerating(true);
      setResultUrl(undefined);

      // Validate File and Input Data
      console.log("[Frontend:generate] ✅ 1. Validando fileInfo con Zod...");
      GetPresignedURLSchema.parse(fileInfo);
      console.log("[Frontend:generate] ✅ 1. fileInfo válido");

      // Obtain presigned url to upload file to R2
      console.log(
        "[Frontend:generate] 🔑 2. Solicitando presigned URL a R2...",
      );
      const presignedURL: PresignedURL = await getPresignedURL(fileInfo);
      console.log(
        "[Frontend:generate] ✅ 2. Presigned URL obtenida:",
        presignedURL,
      );

      // Upload picture
      console.log(
        "[Frontend:generate] 📤 3. Subiendo imagen a R2...",
        presignedURL.upload_url,
      );
      const isUploaded = await uploadToR2({
        uploadUrl: presignedURL.upload_url,
        file,
      });
      console.log("[Frontend:generate] 📤 3. Upload result:", isUploaded);

      // Throw error if picture was not uploaded
      if (!isUploaded) {
        throw new Error("Failed to upload picture");
      }
      console.log(
        "[Frontend:generate] ✅ 3. Imagen subida correctamente. Object key:",
        presignedURL.object_key,
      );

      // Now generate the image
      console.log(
        "[Frontend:generate] 🎨 4. Enviando job de generación al backend...",
      );
      const job = await generatePortrait({
        input_data: data,
        tool: "portrait",
        input_image_keys: [presignedURL.object_key],
      });
      console.log("[Frontend:generate] ✅ 4. Job creado:", job);

      setJobId(job.id);
      console.log(
        "[Frontend:generate] ⏳ 5. Esperando resultado del job ID:",
        job.id,
      );
    } catch (error) {
      console.error("[Frontend:generate] 💥 Error en el flujo:", error);
      if (error instanceof Error) {
        console.error(`[Frontend:generate] 💥 Mensaje: ${error.message}`);
      }
      setIsGenerating(false);
    }
  };

  useEffect(() => {
    if (!job) return;
    if (!jobId) return;

    console.log(
      `[Frontend:polling] 📡 Job #${job.id} — status='${job.status}' progress=${job.progress}%`,
      job.output ?? null,
    );

    if (job.status === "completed") {
      const resultUrl =
        job.output?.image_url ?? job.output?.images?.[0] ?? undefined;
      console.log(
        "[Frontend:polling] 🎉 Completado! URL resultado:",
        resultUrl,
      );
      setResultUrl(resultUrl);
      setIsGenerating(false);
    }

    if (job.status === "failed") {
      console.error(
        "[Frontend:polling] ❌ Job fallido. Error:",
        job.error_message,
      );
      setIsGenerating(false);
    }
  }, [job, jobId]);

  const reset = () => {
    setIsGenerating(false);
    setProgress(0);
    setResultUrl(undefined);
  };

  return (
    <div className="bg-bg min-h-screen">
      <ServiceHeader
        title="Portraits"
        badge="Portrait Engine"
        description="Upload a portrait, choose a style, and generate premium headshots. Prompts are optional — the core workflow is visual and guided."
        icon={Camera}
      />

      <ServiceLayout
        currentSlug="portraits"
        examples={EXAMPLES}
        sidebar={
          <div>
            <UploadCard
              label="Upload Portrait"
              description="Front-facing photos work best"
              value={file}
              onUpload={(file) => {
                // if (!file) return;
                setFile(file);
              }}
            />

            <div className="mt-6">
              <div className="flex items-center gap-2 mb-3">
                <Wand2 size={14} style={{ color: C.pink }} />
                <span
                  className="text-sm font-bold uppercase tracking-wider"
                  style={{ fontFamily: FONT_UI, color: C.text }}
                >
                  Style
                </span>
              </div>
              <div className="grid grid-cols-2 gap-3">
                {STYLE_OPTIONS.map((o) => (
                  <OptionCard
                    key={o.id}
                    selected={input?.style === o.id}
                    onClick={() =>
                      setInput((prev: PortraitDraft) => ({
                        ...prev,
                        style: o.id,
                      }))
                    }
                    label={o.label}
                    badge={o.badge}
                  />
                ))}
              </div>
            </div>

            <div className="mt-6">
              <div className="flex items-center gap-2 mb-3">
                <Crop size={14} style={{ color: C.pink }} />
                <span
                  className="text-sm font-bold uppercase tracking-wider"
                  style={{ fontFamily: FONT_UI, color: C.text }}
                >
                  Aspect Ratio
                </span>
              </div>
              <div className="grid grid-cols-3 gap-3">
                {ASPECT_OPTIONS.map((o) => (
                  <OptionCard
                    key={o.id}
                    selected={input?.aspect === o.id}
                    onClick={() =>
                      setInput((prev: PortraitDraft) => ({
                        ...prev,
                        aspect: o.id,
                      }))
                    }
                    label={o.label}
                  />
                ))}
              </div>
            </div>

            <div className="mt-6">
              <div className="flex items-center gap-2 mb-3">
                <Images size={14} style={{ color: C.pink }} />
                <span
                  className="text-sm font-bold uppercase tracking-wider"
                  style={{ fontFamily: FONT_UI, color: C.text }}
                >
                  Output Count
                </span>
              </div>
              <div className="grid grid-cols-3 gap-3">
                {COUNT_OPTIONS.map((o) => (
                  <OptionCard
                    key={o.id}
                    selected={input?.count === o.id}
                    onClick={() =>
                      setInput((prev: PortraitDraft) => ({
                        ...prev,
                        count: o.id,
                      }))
                    }
                    label={o.label}
                  />
                ))}
              </div>
            </div>

            <AdvancedSettings title="Optional Instructions">
              <div className="space-y-2">
                <label
                  className="text-sm font-semibold"
                  style={{ fontFamily: FONT_UI, color: C.text }}
                >
                  Additional notes
                </label>
                <textarea
                  value={input?.prompt ?? ""}
                  onChange={(e) =>
                    setInput((prev: PortraitDraft) => ({
                      ...prev,
                      prompt: e.target.value,
                    }))
                  }
                  placeholder="Ex: neutral background, subtle smile, no heavy retouching..."
                  className="w-full rounded-2xl p-3 text-sm outline-none"
                  style={{
                    fontFamily: FONT_UI,
                    color: C.text,
                    background: "rgba(255,255,255,0.03)",
                    border: `1px solid ${C.border}`,
                    minHeight: 92,
                    resize: "vertical",
                  }}
                />
              </div>
            </AdvancedSettings>

            <div className="mt-6">
              {isError && (
                <p
                  className="text-sm mb-3 text-center text-pink-500"
                  style={{ fontFamily: FONT_UI }}
                >
                  {error instanceof Error ? error.message : "Process failed"}
                </p>
              )}
              {!canGenerate && (
                <p
                  className="text-sm mb-3 text-center text-pink-500"
                  style={{ fontFamily: FONT_UI }}
                >
                  Upload a portrait to unlock generation.
                </p>
              )}
              <GenerateButton
                onClick={() => {
                  if (!user) {
                    setLoginOpen(true);
                    return;
                  }

                  const result = PromptSchema.safeParse(input);

                  if (!result.success) {
                    console.error(result.error);
                    return;
                  }

                  generate(fileInfo, result.data);

                  // generate({ input_data: result.data, tool: "portrait" });
                }}
                loading={isGenerating}
                disabled={!canGenerate}
                text="Generate portraits"
                loadingText="Rendering portraits..."
              />
            </div>
          </div>
        }
      >
        <ResultCard
          isGenerating={isGenerating}
          progress={progress}
          resultUrl={resultUrl}
          useSlider
          beforeUrl={beforePreviewUrl}
          onReset={resultUrl ? reset : undefined}
        />
      </ServiceLayout>
      <LoginDialog open={loginOpen} onClose={() => setLoginOpen(false)} />
    </div>
  );
}
