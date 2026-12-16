// KOI POND – pond floor: procedural gravel/silt, sun light with shadows (fish shadows land here)
// and animated caustics from the water surface.
Shader "KoiPond/PondBottom"
{
    Properties
    {
        _ColorA ("Silt", Color) = (0.42, 0.38, 0.30, 1)
        _ColorB ("Gravel", Color) = (0.26, 0.25, 0.21, 1)
        _ColorMoss ("Moss", Color) = (0.20, 0.28, 0.16, 1)
        _GravelScale ("Gravel Scale", Float) = 18
        _CausticScale ("Caustic Scale", Float) = 3.2
        _CausticSpeed ("Caustic Speed", Float) = 0.8
        _CausticStrength ("Caustic Strength", Float) = 1.4
    }
    SubShader
    {
        Tags { "RenderType" = "Opaque" "Queue" = "Geometry" "RenderPipeline" = "UniversalPipeline" }

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        CBUFFER_START(UnityPerMaterial)
            half4 _ColorA, _ColorB, _ColorMoss;
            float _GravelScale, _CausticScale, _CausticSpeed, _CausticStrength;
        CBUFFER_END
        ENDHLSL

        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode" = "UniversalForward" }
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

            struct Attributes { float4 positionOS : POSITION; float3 normalOS : NORMAL; };
            struct Varyings { float4 positionCS : SV_POSITION; float3 positionWS : TEXCOORD0; float3 normalWS : TEXCOORD1; float fog : TEXCOORD2; };

            Varyings vert (Attributes v)
            {
                Varyings o;
                o.positionWS = TransformObjectToWorld(v.positionOS.xyz);
                o.normalWS = TransformObjectToWorldNormal(v.normalOS);
                o.positionCS = TransformWorldToHClip(o.positionWS);
                o.fog = ComputeFogFactor(o.positionCS.z);
                return o;
            }

            float2 Hash2 (float2 p)
            {
                p = float2(dot(p, float2(127.1, 311.7)), dot(p, float2(269.5, 183.3)));
                return frac(sin(p) * 43758.5453);
            }
            // returns (F1, F2) cell distances
            float2 Voronoi (float2 x, float t)
            {
                float2 n = floor(x), f = frac(x);
                float f1 = 8, f2 = 8;
                for (int j = -1; j <= 1; j++)
                for (int k = -1; k <= 1; k++)
                {
                    float2 g = float2(k, j);
                    float2 o = Hash2(n + g);
                    o = 0.5 + 0.5 * sin(t + 6.2831 * o);
                    float d = length(g + o - f);
                    if (d < f1) { f2 = f1; f1 = d; } else if (d < f2) { f2 = d; }
                }
                return float2(f1, f2);
            }
            float Caustics (float2 p, float t)
            {
                float2 a = Voronoi(p, t);
                float2 b = Voronoi(p * 1.37 + 3.1, -t * 0.8);
                float ca = 1 - smoothstep(0.0, 0.10, a.y - a.x);
                float cb = 1 - smoothstep(0.0, 0.14, b.y - b.x);
                return saturate(ca * 0.7 + cb * 0.5);
            }

            half4 frag (Varyings i) : SV_Target
            {
                float2 uv = i.positionWS.xz;
                float2 g = Voronoi(uv * _GravelScale, 0);
                float pebble = smoothstep(0.55, 0.15, g.x);
                float silt = Voronoi(uv * 1.3, 0).x;
                float3 alb = lerp(_ColorA.rgb, _ColorB.rgb, pebble * 0.7);
                alb = lerp(alb, _ColorMoss.rgb, smoothstep(0.35, 0.7, silt) * 0.5);
                alb *= 0.85 + 0.3 * frac(sin(dot(floor(uv * _GravelScale), float2(12.9, 78.2))) * 437.5);

                float3 n = normalize(i.normalWS);
                Light sun = GetMainLight(TransformWorldToShadowCoord(i.positionWS));
                float ndl = saturate(dot(n, sun.direction));
                float c = Caustics(uv * _CausticScale, _Time.y * _CausticSpeed);
                float3 direct = sun.color * ndl * sun.shadowAttenuation * (0.8 + c * _CausticStrength);
                float3 col = alb * (direct + SampleSH(n));
                col = MixFog(col, i.fog);
                return half4(col, 1);
            }
            ENDHLSL
        }

        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode" = "DepthOnly" }
            ZWrite On ColorMask R
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            float4 vert (float4 p : POSITION) : SV_POSITION { return TransformObjectToHClip(p.xyz); }
            half frag () : SV_Target { return 0; }
            ENDHLSL
        }
    }
}
