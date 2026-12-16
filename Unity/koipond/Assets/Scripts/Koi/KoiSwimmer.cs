using UnityEngine;

namespace KoiPond.Koi
{
    /// <summary>
    /// F5 test swimmer: soft wandering path inside an elliptical pond, steering back from the edge,
    /// plus an additive spine bend toward the turn so the fish curves instead of sliding sideways.
    /// The swim clip (Koi_Swim_Slow) plays underneath on the Animator.
    /// </summary>
    public class KoiSwimmer : MonoBehaviour
    {
        [Header("Pond")]
        public Vector2 pondHalfSize = new Vector2(1.5f, 2.3f);
        public float depth = -0.22f;

        [Header("Swimming")]
        public float speed = 0.16f;          // m/s
        public float wanderTurn = 30f;       // deg/s
        public float maxTurn = 55f;          // deg/s
        public float seed = 0.37f;

        [Header("Body bend")]
        public float bendPerTurn = 0.7f;     // total chain bend (deg) per deg/s of turn
        public float maxBend = 40f;

        static readonly string[] SpineBones = { "Spine_01", "Spine_02", "Spine_03", "Spine_04", "Spine_05", "Spine_06", "Spine_07", "Tail_01", "Tail_02" };
        static readonly float[] SpineWeights = { 0.4f, 0.6f, 0.8f, 1f, 1.1f, 1.2f, 1.2f, 1.1f, 1f };

        Transform[] _spine;
        float _heading, _yawRate, _time, _weightSum;
        Vector3 _pos;

        void Start()
        {
            _spine = new Transform[SpineBones.Length];
            for (int i = 0; i < SpineBones.Length; i++)
            {
                _spine[i] = FindDeep(transform, SpineBones[i]);
                _weightSum += SpineWeights[i];
            }
            _pos = transform.position;
            _heading = transform.eulerAngles.y;
            var anim = GetComponentInChildren<Animator>();
            if (anim) anim.speed = Mathf.Clamp(speed / 0.16f, 0.6f, 1.6f);
        }

        void Update()
        {
            float dt = Time.deltaTime;
            _time += dt;

            float desired = (Mathf.PerlinNoise(seed * 10f, _time * 0.12f) - 0.5f) * 2f * wanderTurn;

            // steer back toward the middle as the fish nears the edge of the ellipse
            var p = new Vector2(_pos.x / pondHalfSize.x, _pos.z / pondHalfSize.y);
            float r = p.magnitude;
            if (r > 0.55f)
            {
                var toCentre = new Vector3(-_pos.x, 0, -_pos.z);
                float ang = Vector3.SignedAngle(Forward, toCentre, Vector3.up);
                desired += Mathf.Clamp(ang, -90f, 90f) * Mathf.Clamp01((r - 0.55f) / 0.4f) * 1.4f;
            }

            _yawRate = Mathf.Lerp(_yawRate, Mathf.Clamp(desired, -maxTurn, maxTurn), 1f - Mathf.Exp(-dt * 1.2f));
            _heading += _yawRate * dt;
            _pos += Forward * (speed * dt);
            _pos.y = depth + Mathf.Sin(_time * 0.25f + seed * 6f) * 0.03f;
            transform.SetPositionAndRotation(_pos, Quaternion.Euler(0f, _heading, 0f));
        }

        void LateUpdate()
        {
            if (_spine == null) return;
            float bend = Mathf.Clamp(_yawRate * bendPerTurn, -maxBend, maxBend);
            for (int i = 0; i < _spine.Length; i++)
            {
                if (!_spine[i]) continue;
                float a = -bend * SpineWeights[i] / _weightSum;
                _spine[i].rotation = Quaternion.AngleAxis(a, Vector3.up) * _spine[i].rotation;
            }
        }

        Vector3 Forward => Quaternion.Euler(0f, _heading, 0f) * Vector3.forward;

        static Transform FindDeep(Transform t, string name)
        {
            if (t.name == name) return t;
            foreach (Transform c in t)
            {
                var f = FindDeep(c, name);
                if (f) return f;
            }
            return null;
        }
    }
}
