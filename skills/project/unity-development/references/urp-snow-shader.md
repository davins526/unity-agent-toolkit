# Снежный шейдер поверх URP SimpleLit (наш `MOTF/Snow Lit`)

Когда нужен снег на ветвях, стволах, камнях и пропсах без пересборки мешей, а Shader Graph руками не собрать:
скопировать URP `SimpleLit` в проект и добавить в forward-пасс бленд по маске «мировой верх».

## Файлы (копии из `Library/PackageCache/com.unity.render-pipelines.universal@*/Shaders/`)

- `SimpleLit.shader` → `SnowLit.shader`:
  - `Shader "MOTF/Snow Lit"`;
  - все `#include "Packages/.../SimpleLit*.hlsl"` заменить на локальные `SnowLit*.hlsl` (Input/ForwardPass/DepthNormals/Meta/GBuffer —
    иначе `Couldn't open include file 'SimpleLitInput.hlsl'` и маджента);
  - убрать строку `CustomEditor "...SimpleLitShader"` (дефолтный инспектор показывает все свойства, включая снежные);
  - в `Properties` добавить блок `[Header(Snow)]`: `_SnowColor`, `_SnowAmount (0..1)`, `_SnowThreshold (0..1)`,
    `_SnowSoftness (0.01..1)`, `_SnowNoiseScale`, `_SnowNoiseStrength (0..1)`, `_SnowSmoothness`, `_SnowSpecular`, `_SnowTint`.
- `SnowLitInput.hlsl`: в `CBUFFER_START(UnityPerMaterial)` добавить те же поля (иначе SRP Batcher и uniform'ы разъедутся),
  функции `SnowHash21`, `SnowValueNoise` и маску:

```hlsl
half ComputeSnowMask(float3 positionWS, half3 normalWS)
{
    float2 p = positionWS.xz * _SnowNoiseScale + positionWS.y * 0.15;
    float n = SnowValueNoise(p) * 0.65 + SnowValueNoise(p * 2.3 + 17.0) * 0.35;
    half up = saturate(normalWS.y);
    half mask = smoothstep(_SnowThreshold, _SnowThreshold + max(_SnowSoftness, 0.01), up + (n - 0.5) * _SnowNoiseStrength);
    return saturate(mask * _SnowAmount);
}
```

- `SnowLitForwardPass.hlsl` в `LitPassFragmentSimple` — после `InitializeInputData(...)`:

```hlsl
half3 geomNormalWS = normalize(input.normalWS.xyz);        // ВЕРШИННАЯ мировая нормаль, не inputData.normalWS!
half snowMask = ComputeSnowMask(input.positionWS, geomNormalWS);
surfaceData.albedo = lerp(surfaceData.albedo, _SnowColor.rgb, snowMask);
surfaceData.specular = lerp(surfaceData.specular, half3(_SnowSpecular, _SnowSpecular, _SnowSpecular), snowMask);
surfaceData.smoothness = lerp(surfaceData.smoothness, _SnowSmoothness, snowMask);
surfaceData.occlusion = lerp(surfaceData.occlusion, 1.0h, snowMask);
```

## Грабли (стоили по циклу компиляции каждая)

1. **Нормаль для маски — вершинная.** `inputData.normalWS` при включённом `_NORMALMAP` — результат `TransformTangentToWorld(normalTS)`;
   у FBX-деревьев с кривой тангентной базой он давал `mask≈0` и снега не было вообще, хотя шейдер компилировался.
   В `Varyings` `SimpleLit` поле `normalWS` (half4 при `_NORMALMAP`, half3 без) — это вершинная нормаль в мире; брать её `.xyz`.
2. **SimpleLit не читает `_Smoothness`.** `SampleSpecularSmoothness` берёт гладкость из `_SpecColor.a` при keyword `_SPECULAR_COLOR`,
   а без keyword возвращает `half4(0,0,0,1)` = гладкость 1 (блистящий пластик). В материале ставить `_SpecColor = (s,s,s, smooth)`,
   `EnableKeyword("_SPECULAR_COLOR")`, `DisableKeyword("_SPECGLOSSMAP")`, `DisableKeyword("_GLOSSINESS_FROM_BASE_ALPHA")`;
   снежный бленд всё равно перекрывает `surfaceData.smoothness` до `_SnowSmoothness` (0.06–0.08).
3. **Отладка маски.** Команда, временно ставящая `_SnowColor = (1,0,0)` на все снежные материалы: красные участки сразу показывают,
   где маска сработала (листва/ветви/ствол/камни). После проверки вернуть сине-белый.
4. **Cutout-листва**: `_AlphaClip=1`, `_Cutoff≈0.5`, `_Cull=0`, keyword `_ALPHATEST_ON`; базовый цвет листвы приглушить
   в холодный (`(0.52,0.57,0.63)`), иначе зелёные листья летом поверх снега.
5. **Порог по типу ассета** (маска = `smoothstep(thr, thr+soft, normalWS.y + шум)`): листва 0.05/0.35, трава 0.06/0.40,
   кусты 0.10/0.38, ветви/ствол 0.28–0.35/0.30, камни 0.30/0.30 (noiseScale 0.7). Порог 0.45–0.5 на тонких ветвях даёт
   снег полосками в 1–2 пикселя и «ничего не видно».
6. **Процедурные сугробы** (dome-меш): нижнее кольцо утопить под террейн (y = −0.3 м, «юбка»), иначе край копланарен
   снежному террейну и даёт бирюзовые z-fight пятна; материал сугроба — тот же SnowLit с `_SnowAmount=1`, `_SnowThreshold=0`,
   `_SpecColor` α≈0.06.
7. **Шейдер и материалы в проекте.** Шейдер компилируется при импорте; после правки include'ов/кода переимпортировать шейдер
   (Refresh) — материал, ссылающийся на guid шейдера, подхватит новую версию сам.

## Ночная сцена + снег (значения, которые дали рабочую базу)

- Луна: directional, цвет ≈ (0.60,0.70,0.95), intensity 0.55–0.65, soft shadows 0.9, поворот ≈ (42,205,0).
- Ambient Trilight: sky (0.085,0.12,0.225), equator (0.065,0.09,0.155), ground (0.02,0.028,0.055).
- Fog: ExponentialSquared, цвет (0.075,0.105,0.175), density 0.012–0.014 (видимость ~150 м, горизонт тонет).
- Post Volume (профиль — ассет, правится как обычный Volume): ACES, ColorAdjustments (postExposure +0.35, contrast 8,
  colorFilter (0.92,0.96,1.04), saturation −8), WhiteBalance (−8/+4), Bloom (threshold 0.85, intensity 0.4, scatter 0.65,
  tint (0.82,0.88,1)), Vignette (0.24).
- Terrain-слои снега: smoothness 0.03–0.09, normalScale 0.25–0.45 — иначе снег «мокрый лёд» с белым бликом.
- Вода ночью: base color (0.04,0.065,0.11), smoothness 0.88, metallic 0.
- Equirect-небо: свой skybox-шейдер (`u=atan2(rd.z,rd.x)*0.5/PI+0.5`, `v=asin(rd.y)/PI+0.5`, `_Rotation` вокруг Y,
  `_Exposure`, `_Tint`) — `Shader.Find("Skybox/Panorama")` может не найтись; панораму 4096×2048 генерировать
  процедурно PIL/numpy (градиент, облака value-noise с блюром, луна диск+гало, звёзды, полоса Млечного пути).
