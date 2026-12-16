// Koi fins: thin, translucent membranes. Two-sided wrap lighting plus light
// transmitted through the fin, so a fin seen edge-on or from behind the sun
// stays milky-white instead of going grey like a plain lit surface.
Shader "KoiPond/Fin"
{
    Properties
    {
        _BaseMap ("Base Map (RGB, A = opacity)", 2D) = "white" {}
        _BaseColor ("Tint", Color) = (1, 1, 1, 1)
        _Wrap ("Wrap Lighting", Range(0, 1)) = 0.6
        _TransColor ("Transmission Color", Color) = (1.0, 0.93, 0.85, 1)
        _Transmission ("Transmission", Range(0, 2)) = 0.8
        _Ambient ("Ambient Boost", Range(0, 2)) = 1.0
        _Opacity ("Opacity", Range(0, 1)) = 1.0
    }
    SubShader
    {
        Tags { "RenderType" = "Transparent" "Queue" = "AlphaTest+49" "RenderPipeline" = "UniversalPipeline" }
        Pass
        {
            Name "Forward"
            Tags { "LightMode" = "UniversalForward" }
            Blend SrcAlpha OneMinusSrcAlpha
            ZWrite Off
            Cull Off

            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile_fragment _ _SHADOWS_SOFT
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

            TEXTURE2D(_BaseMap); SAMPLER(sampler_BaseMap);
            CBUFFER_START(UnityPerMaterial)
                float4 _BaseMap_ST;
                half4 _BaseColor, _TransColor;
                half _Wrap, _Transmission, _Ambient, _Opacity;
            CBUFFER_END

            struct A { float4 positionOS : POSITION; float3 normalOS : NORMAL; float2 uv : TEXCOORD0; };
            struct V { float4 positionCS : SV_POSITION; float2 uv : TEXCOORD0; float3 positionWS : TEXCOORD1; float3 normalWS : TEXCOORD2; };

            V vert (A v)
            {
                V o;
                o.positionWS = TransformObjectToWorld(v.positionOS.xyz);
                o.positionCS = TransformWorldToHClip(o.positionWS);
                o.normalWS = TransformObjectToWorldNormal(v.normalOS);
                o.uv = TRANSFORM_TEX(v.uv, _BaseMap);
                return o;
            }

            half4 frag (V i, bool front : SV_IsFrontFace) : SV_Target
            {
                half4 tex = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, i.uv) * _BaseColor;
                float3 N = normalize(i.normalWS) * (front ? 1 : -1);
                float3 Vd = normalize(GetWorldSpaceViewDir(i.positionWS));
                Light sun = GetMainLight(TransformWorldToShadowCoord(i.positionWS));
                half atten = lerp(0.6, 1.0, sun.shadowAttenuation);
                half ndl = dot(N, sun.direction);
                half wrap = saturate((ndl + _Wrap) / (1 + _Wrap));
                // light passing through the membrane, strongest looking toward the sun
                half thru = saturate(-ndl) * (0.5 + 0.5 * saturate(dot(-Vd, sun.direction)));
                half3 amb = SampleSH(N) * _Ambient;
                half3 col = tex.rgb * (amb + sun.color * atten * wrap)
                          + _TransColor.rgb * tex.rgb * sun.color * atten * thru * _Transmission;
                return half4(col, tex.a * _Opacity);
            }
            ENDHLSL
        }
    }
}
