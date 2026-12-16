// KOI POND – pond water surface (URP). Refraction through the opaque texture, depth tint,
// procedural ripples, sky fresnel and a sun glint. Needs Opaque Texture + Depth Texture on the URP asset.
Shader "KoiPond/Water"
{
    Properties
    {
        _ShallowColor ("Shallow Color", Color) = (0.36, 0.58, 0.50, 1)
        _DeepColor ("Deep Color", Color) = (0.06, 0.21, 0.22, 1)
        _DepthMax ("Depth For Deep Color (m)", Float) = 1.0
        _Clarity ("Clarity", Range(0, 1)) = 0.8
        _WaveScale ("Ripple Scale", Float) = 2.2
        _WaveSpeed ("Ripple Speed", Float) = 0.6
        _WaveStrength ("Ripple Strength", Range(0, 0.3)) = 0.06
        _Refraction ("Refraction", Range(0, 0.1)) = 0.015
        _SkyColor ("Sky Reflection", Color) = (0.78, 0.86, 0.92, 1)
        _FresnelPower ("Fresnel Power", Float) = 5
        _Specular ("Sun Glint", Float) = 1.5
        _Gloss ("Glint Sharpness", Float) = 600
        _BottomY ("Pond Floor Height (world)", Float) = -0.7
    }
    SubShader
    {
        Tags { "RenderType" = "Transparent" "Queue" = "Transparent-10" "RenderPipeline" = "UniversalPipeline" }
        Pass
        {
            Name "Water"
            Tags { "LightMode" = "UniversalForward" }
            Blend One Zero
            ZWrite Off
            Cull Back

            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareOpaqueTexture.hlsl"

            CBUFFER_START(UnityPerMaterial)
                half4 _ShallowColor, _DeepColor, _SkyColor;
                float _DepthMax, _Clarity, _WaveScale, _WaveSpeed, _WaveStrength, _Refraction;
                float _FresnelPower, _Specular, _Gloss, _BottomY;
            CBUFFER_END

            struct Attributes { float4 positionOS : POSITION; };
            struct Varyings { float4 positionCS : SV_POSITION; float3 positionWS : TEXCOORD0; float4 screenPos : TEXCOORD1; };

            Varyings vert (Attributes v)
            {
                Varyings o;
                o.positionWS = TransformObjectToWorld(v.positionOS.xyz);
                o.positionCS = TransformWorldToHClip(o.positionWS);
                o.screenPos = ComputeScreenPos(o.positionCS);
                return o;
            }

            float Ripples (float2 p, float t)
            {
                float v = 0;
                v += sin(dot(p, float2( 1.0,  0.6)) * 1.7 + t * 1.3) * 0.50;
                v += sin(dot(p, float2(-0.7,  1.0)) * 2.3 + t * 1.1) * 0.35;
                v += sin(dot(p, float2( 0.3, -1.0)) * 3.9 + t * 1.9) * 0.20;
                v += sin(dot(p, float2(-1.0, -0.4)) * 6.1 + t * 2.7) * 0.12;
                v += sin(dot(p, float2( 0.8, -0.9)) * 9.7 + t * 3.4) * 0.06;
                return v;
            }

            half4 frag (Varyings i) : SV_Target
            {
                float t = _Time.y * _WaveSpeed;
                float2 p = i.positionWS.xz * _WaveScale;
                const float e = 0.02;
                float dx = Ripples(p + float2(e, 0), t) - Ripples(p - float2(e, 0), t);
                float dz = Ripples(p + float2(0, e), t) - Ripples(p - float2(0, e), t);
                float3 n = normalize(float3(-dx / (2 * e) * _WaveStrength, 1, -dz / (2 * e) * _WaveStrength));

                float2 suv = i.screenPos.xy / i.screenPos.w;
                float surfaceDepth = i.screenPos.w;
                float2 ruv = suv + n.xz * _Refraction;
                float thick = LinearEyeDepth(SampleSceneDepth(ruv), _ZBufferParams) - surfaceDepth;
                if (thick < 0) { ruv = suv; thick = LinearEyeDepth(SampleSceneDepth(suv), _ZBufferParams) - surfaceDepth; }
                // the depth texture can be missing (offscreen renders, some devices): never let the
                // water look deeper than the pond floor along this view ray
                float3 Vray = normalize(GetWorldSpaceViewDir(i.positionWS));
                float floorPath = (i.positionWS.y - _BottomY) / max(Vray.y, 0.15);
                thick = clamp(thick, 0, floorPath);

                float3 under = SampleSceneColor(ruv);
                float d = saturate(thick / _DepthMax);
                float3 waterCol = lerp(_ShallowColor.rgb, _DeepColor.rgb, d);
                float trans = exp(-thick * (1 - _Clarity) * 4.0);
                float3 tinted = under * lerp(1.0.xxx, _ShallowColor.rgb * 1.5, 0.35);
                float3 col = lerp(waterCol, tinted, trans);

                float3 V = normalize(GetWorldSpaceViewDir(i.positionWS));
                float fres = lerp(0.02, 1.0, pow(1 - saturate(dot(n, V)), _FresnelPower));
                Light sun = GetMainLight();
                float3 H = normalize(sun.direction + V);
                float spec = pow(saturate(dot(n, H)), _Gloss) * _Specular;
                col = lerp(col, _SkyColor.rgb, fres) + spec * sun.color;
                return half4(col, 1);
            }
            ENDHLSL
        }
    }
}
