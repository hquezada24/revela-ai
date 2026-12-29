"use client";

import { useEffect, useState, useRef, useCallback } from "react";
import { Camera, Crop, Wand2, ChevronDown, Check } from "lucide-react";
import C from "@/styles/colors";
import { FONT_UI } from "@/styles/fonts";
import ServiceLayout from "@/components/services/ServiceLayout";
import ServiceHeader from "@/components/services/ServiceHeader";
import UploadCard from "@/components/services/UploadCard";
import OptionCard from "@/components/services/OptionCard";
import AdvancedSettings from "@/components/services/AdvancedSettings";
import GenerateButton from "@/components/services/GenerateButton";
import ImageRightsConsent from "@/components/services/ImageRightsConsent";
import ResultCard from "@/components/services/ResultCard";
import {
  PromptSchema,
  Prompt,
  GetPresignedURL,
  GetPresignedURLSchema,
  PresignedURL,
  presignRequestFor,
} from "@/schemas/portraits.schema";
import { z } from "zod";
import useGeneratePortrait from "@/hooks/useGeneratePortrait";
import useJob from "@/hooks/useJob";
import usePresignedURL from "@/hooks/usePresignedURL";
import useUploadToR2 from "@/hooks/useUploadToR2";
import useAuth from "@/hooks/useAuth";
import useClickOutside from "@/hooks/useClickOutside";
import LoginDialog from "@/components/auth/LoginDialog";

type PortraitStyle = "studio" | "executive" | "creative" | "cinematic";
export type Aspect = "1:1" | "3:4" | "4:5" | "9:16" | "16:9" | "4:3" | "21:9";
type PortraitDraft = Partial<z.infer<typeof PromptSchema>>;

const STYLE_OPTIONS: { id: PortraitStyle; label: string; badge?: string }[] = [
  { id: "studio", label: "Studio Natural", badge: "Best" },
  { id: "executive", label: "Executive Clean" },
  { id: "creative", label: "Creative Editorial" },
  { id: "cinematic", label: "Cinematic Contrast" },
];

interface AspectOption {
  id: Aspect;
  label: string;
  badge?: string;
  description: string;
  boxClass: string;
}

const ASPECT_OPTIONS: AspectOption[] = [
  {
    id: "3:4",
    label: "3:4 Portrait",
    badge: "Default",
    description: "Standard headshot & executive portrait",
    boxClass: "w-3 h-4",
  },
  {
    id: "1:1",
    label: "1:1 Square",
    badge: "Instagram",
    description: "Avatars, profile pictures & Instagram square posts",
    boxClass: "w-3.5 h-3.5",
  },
  {
    id: "4:5",
    label: "4:5 Portrait",
    badge: "Instagram",
    description: "Instagram feed posts (maximum feed height)",
    boxClass: "w-3 h-3.5",
  },
  {
    id: "9:16",
    label: "9:16 Vertical",
    badge: "Phone Wallpaper",
    description: "Instagram Stories, Reels, TikTok & mobile wallpapers",
    boxClass: "w-2.5 h-4.5",
  },
  {
    id: "16:9",
    label: "16:9 Landscape",
    badge: "YouTube / Desktop",
    description: "YouTube wallpapers/banners, video thumbnails & desktop",
    boxClass: "w-4.5 h-2.5",
  },
  {
    id: "4:3",
    label: "4:3 Classic",
    description: "Standard landscape & classic editorial print",
    boxClass: "w-4 h-3",
  },
  {
    id: "21:9",
    label: "21:9 Ultrawide",
    badge: "Cinematic",
    description: "Ultrawide monitor wallpaper & cinematic landscape",
    boxClass: "w-5 h-2",
  },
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
  const [aspectDropdownOpen, setAspectDropdownOpen] = useState(false);
  const aspectRef = useRef<HTMLDivElement>(null);
  useClickOutside(
    aspectRef,
    useCallback(() => setAspectDropdownOpen(false), []),
  );

  const { user, fetchUser } = useAuth();
  const [isGenerating, setIsGenerating] = useState(false);
  const [progress, setProgress] = useState(0);
  // Wrong type/size on selection, or R2 refusing the upload
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [resultUrl, setResultUrl] = useState<string | undefined>(undefined);
  const [beforePreviewUrl, setBeforePreviewUrl] = useState<string | undefined>(
    undefined,
  );
  const {
    mutateAsync: generatePortrait,
    error,
    isError,
  } = useGeneratePortrait();
  const [input, setInput] = useState<PortraitDraft>({
    style: "studio",
    aspect: "3:4",
  });
  const [file, setFile] = useState<File | null>(null);
  // Consent is given for one specific photo: reset when the photo changes
  const [rightsConfirmed, setRightsConfirmed] = useState(false);
  const [jobId, setJobId] = useState<number | null>(null);
  const { data: job } = useJob(jobId);
  const { mutateAsync: getPresignedURL } = usePresignedURL();
  const { mutateAsync: uploadToR2 } = useUploadToR2();
  const canGenerate =
    PromptSchema.safeParse(input).success && Boolean(file) && rightsConfirmed;

  const selectedAspect =
    ASPECT_OPTIONS.find((a) => a.id === input?.aspect) || ASPECT_OPTIONS[0];

  useEffect(() => {
    if (!file) {
      setBeforePreviewUrl(undefined);
      return;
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
      if (!canGenerate || !file) {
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
      setUploadError(null);
      console.log(
        "[Frontend:generate] ✅ 3. Imagen subida correctamente. Object key:",
        presignedURL.object_key,
      );

      // Now generate the image
      console.log(
        "[Frontend:generate] 🎨 4. Enviando job de generación al backend...",
      );
      const createdJob = await generatePortrait({
        input_data: data,
        tool: "portrait",
        input_image_keys: [presignedURL.object_key],
        image_rights_confirmed: true,
      });
      console.log("[Frontend:generate] ✅ 4. Job creado:", createdJob);

      setJobId(createdJob.id);
      // The job's tokens were just charged: show the new balance
      void fetchUser();
      console.log(
        "[Frontend:generate] ⏳ 5. Esperando resultado del job ID:",
        createdJob.id,
      );
    } catch (error) {
      console.error("[Frontend:generate] 💥 Error en el flujo:", error);
      if (error instanceof Error && error.message === "Failed to upload image.") {
        // R2 refuses a file whose size or type differs from the signed ones
        setUploadError("We couldn't upload this photo. Please choose it again.");
      }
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
      const completedUrl: string | undefined =
        (job.output?.images?.[0] as string | undefined) ?? undefined;
      console.log(
        "[Frontend:polling] 🎉 Completado! URL resultado:",
        completedUrl,
      );
      setResultUrl(completedUrl);
      setIsGenerating(false);
    }

    if (job.status === "failed") {
      console.error(
        "[Frontend:polling] ❌ Job fallido. Error:",
        job.error_message,
      );
      setIsGenerating(false);
      // A failed job gives its tokens back
      void fetchUser();
    }
  }, [job, jobId, fetchUser]);

  const reset = () => {
    setIsGenerating(false);
    setProgress(0);
    setResultUrl(undefined);
  };

  const handleGenerateClick = () => {
    if (!user) {
      setLoginOpen(true);
      return;
    }

    const result = PromptSchema.safeParse(input);
    if (!result.success) {
      console.error(result.error);
      return;
    }

    if (!file) return;
    const request = presignRequestFor(file);
    if (!request.success) {
      setUploadError(request.error.issues[0]?.message ?? "Invalid image.");
      return;
    }

    generate(request.data, result.data);
  };

  const handleFileSelected = (selected: File | null) => {
    // Consent is given for one specific photo
    setRightsConfirmed(false);
    if (!selected) {
      setFile(null);
      setUploadError(null);
      return;
    }
    const request = presignRequestFor(selected);
    if (!request.success) {
      setFile(null);
      setUploadError(request.error.issues[0]?.message ?? "Invalid image.");
      return;
    }
    setUploadError(null);
    setFile(selected);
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
              description="Front-facing photos work best • JPG, PNG, WebP up to 5MB"
              value={file}
              onUpload={handleFileSelected}
            />
            {uploadError && (
              <p
                role="alert"
                className="text-sm mt-2 text-pink-500"
                style={{ fontFamily: FONT_UI }}
              >
                {uploadError}
              </p>
            )}

            {/* Style Preset Option */}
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

            {/* Aspect Ratio Dropdown */}
            <div className="mt-6" ref={aspectRef}>
              <div className="flex items-center gap-2 mb-3">
                <Crop size={14} style={{ color: C.pink }} />
                <span
                  className="text-sm font-bold uppercase tracking-wider"
                  style={{ fontFamily: FONT_UI, color: C.text }}
                >
                  Aspect Ratio
                </span>
              </div>

              {/* Dropdown Container */}
              <div className="relative">
                <button
                  type="button"
                  onClick={() => setAspectDropdownOpen((prev) => !prev)}
                  className="w-full flex items-center justify-between rounded-2xl p-3.5 transition-all duration-200 cursor-pointer text-left"
                  style={{
                    background: aspectDropdownOpen
                      ? "rgba(255,255,255,0.06)"
                      : C.glass,
                    border: `1px solid ${aspectDropdownOpen ? C.pink : C.border}`,
                    boxShadow: aspectDropdownOpen
                      ? "0 0 16px rgba(236,72,153,0.15)"
                      : "none",
                  }}
                >
                  <div className="flex items-center gap-3">
                    <div
                      className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl"
                      style={{
                        background: "rgba(255,255,255,0.04)",
                        border: `1px solid ${C.border}`,
                      }}
                    >
                      <div
                        className={`rounded-xs border border-pink-400 ${selectedAspect.boxClass}`}
                        style={{
                          background: "rgba(236,72,153,0.2)",
                        }}
                      />
                    </div>
                    <div>
                      <div className="flex items-center gap-2">
                        <span
                          className="text-sm font-semibold text-white"
                          style={{ fontFamily: FONT_UI }}
                        >
                          {selectedAspect.label}
                        </span>
                        {selectedAspect.badge && (
                          <span
                            className="rounded px-1.5 py-0.5 text-[10px] font-bold"
                            style={{
                              background: "rgba(236,72,153,0.12)",
                              color: C.pink,
                              border: "1px solid rgba(236,72,153,0.25)",
                            }}
                          >
                            {selectedAspect.badge}
                          </span>
                        )}
                      </div>
                      <p
                        className="text-xs truncate max-w-[210px] sm:max-w-[260px]"
                        style={{ fontFamily: FONT_UI, color: C.muted }}
                      >
                        {selectedAspect.description}
                      </p>
                    </div>
                  </div>

                  <ChevronDown
                    size={16}
                    className="shrink-0 transition-transform duration-200"
                    style={{
                      color: C.muted,
                      transform: aspectDropdownOpen
                        ? "rotate(180deg)"
                        : "rotate(0deg)",
                    }}
                  />
                </button>

                {/* Dropdown Menu */}
                {aspectDropdownOpen && (
                  <div
                    className="absolute left-0 right-0 mt-2 rounded-2xl py-2 overflow-hidden shadow-2xl z-50 max-h-80 overflow-y-auto"
                    style={{
                      background: "#130B24",
                      border: `1px solid ${C.border}`,
                      boxShadow: "0 16px 48px rgba(0,0,0,0.6)",
                    }}
                  >
                    {ASPECT_OPTIONS.map((item) => {
                      const isSelected = item.id === selectedAspect.id;
                      return (
                        <button
                          key={item.id}
                          type="button"
                          onClick={() => {
                            setInput((prev: PortraitDraft) => ({
                              ...prev,
                              aspect: item.id,
                            }));
                            setAspectDropdownOpen(false);
                          }}
                          className={`w-full flex items-center justify-between px-4 py-3 text-left transition-colors duration-150 cursor-pointer ${
                            isSelected
                              ? "bg-[rgba(236,72,153,0.1)]"
                              : "hover:bg-[rgba(255,255,255,0.05)]"
                          }`}
                        >
                          <div className="flex items-center gap-3">
                            <div
                              className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg"
                              style={{
                                background: isSelected
                                  ? "rgba(236,72,153,0.15)"
                                  : "rgba(255,255,255,0.03)",
                                border: `1px solid ${isSelected ? C.pink : C.border}`,
                              }}
                            >
                              <div
                                className={`rounded-xs border ${
                                  isSelected
                                    ? "border-pink-400 bg-[rgba(236,72,153,0.3)]"
                                    : "border-white/40"
                                } ${item.boxClass}`}
                              />
                            </div>
                            <div>
                              <div className="flex items-center gap-2">
                                <span
                                  className={`text-sm font-semibold ${
                                    isSelected ? "text-pink-400" : "text-white"
                                  }`}
                                  style={{ fontFamily: FONT_UI }}
                                >
                                  {item.label}
                                </span>
                                {item.badge && (
                                  <span
                                    className="rounded px-1.5 py-0.5 text-[9px] font-bold"
                                    style={{
                                      background: isSelected
                                        ? "rgba(236,72,153,0.2)"
                                        : "rgba(255,255,255,0.08)",
                                      color: isSelected ? C.pink : C.muted,
                                      border: `1px solid ${
                                        isSelected
                                          ? "rgba(236,72,153,0.4)"
                                          : C.border
                                      }`,
                                    }}
                                  >
                                    {item.badge}
                                  </span>
                                )}
                              </div>
                              <p
                                className="text-xs"
                                style={{
                                  fontFamily: FONT_UI,
                                  color: isSelected ? "#e2e8f0" : C.muted,
                                }}
                              >
                                {item.description}
                              </p>
                            </div>
                          </div>

                          {isSelected && (
                            <Check
                              size={15}
                              className="text-pink-400 shrink-0 ml-2"
                            />
                          )}
                        </button>
                      );
                    })}
                  </div>
                )}
              </div>
            </div>

            {/* Optional Instructions */}
            <div className="mt-6">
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
                    className="w-full rounded-2xl p-3 text-sm outline-none transition-all focus:border-pink-500"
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
            </div>

            {/* Generate Button & Feedback */}
            <div className="mt-6">
              {isError && (
                <p
                  className="text-sm mb-3 text-center text-pink-500 font-medium"
                  style={{ fontFamily: FONT_UI }}
                >
                  {error instanceof Error ? error.message : "Process failed"}
                </p>
              )}
              <div className="mb-4">
                <ImageRightsConsent
                  checked={rightsConfirmed}
                  onChange={setRightsConfirmed}
                  disabled={!file || isGenerating}
                />
              </div>
              {!canGenerate && (
                <p
                  className="text-sm mb-3 text-center text-pink-500"
                  style={{ fontFamily: FONT_UI }}
                >
                  {!file
                    ? "Upload a portrait to unlock generation."
                    : "Confirm you have the right to use this photo."}
                </p>
              )}
              <GenerateButton
                onClick={handleGenerateClick}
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
