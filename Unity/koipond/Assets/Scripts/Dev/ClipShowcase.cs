using UnityEngine;

namespace KoiPond.Dev
{
    // Dev-only: plays one Animator state on this fish, for reviewing clips side by side.
    public class ClipShowcase : MonoBehaviour
    {
        public string state = "Swim_Slow";

        void Start()
        {
            var anim = GetComponentInChildren<Animator>();
            if (anim != null) anim.Play(state, 0, 0f);
        }
    }
}
