import { useEffect, useRef } from 'react'

const GOOGLE_CLIENT_ID = import.meta.env.VITE_GOOGLE_CLIENT_ID?.trim() || ''
let googleScriptPromise

function loadGoogleIdentityScript() {
  if (window.google?.accounts?.id) return Promise.resolve()
  if (!googleScriptPromise) {
    googleScriptPromise = new Promise((resolve, reject) => {
      const script = document.createElement('script')
      script.src = 'https://accounts.google.com/gsi/client'
      script.async = true
      script.defer = true
      script.onload = resolve
      script.onerror = () => {
        googleScriptPromise = undefined
        reject(new Error('Google sign-in could not be loaded. Please try again.'))
      }
      document.head.appendChild(script)
    })
  }
  return googleScriptPromise
}

function GoogleMark() {
  return <span aria-hidden="true" className="font-bold text-lg text-[#4285f4]">G</span>
}

export default function GoogleSignInButton({ mode = 'signin', onCredential, onError }) {
  const buttonContainer = useRef(null)
  const credentialHandler = useRef(onCredential)
  const errorHandler = useRef(onError)
  const buttonText = mode === 'signup' ? 'Sign up with Google' : 'Sign in with Google'

  credentialHandler.current = onCredential
  errorHandler.current = onError

  useEffect(() => {
    if (!GOOGLE_CLIENT_ID) return undefined
    let active = true

    loadGoogleIdentityScript()
      .then(() => {
        if (!active || !buttonContainer.current) return
        window.google.accounts.id.initialize({
          client_id: GOOGLE_CLIENT_ID,
          callback: (response) => {
            if (!response.credential) {
              errorHandler.current?.('Google did not return an account credential. Please try again.')
              return
            }
            credentialHandler.current?.(response.credential)
          },
        })
        const width = Math.min(400, Math.floor(buttonContainer.current.clientWidth))
        window.google.accounts.id.renderButton(buttonContainer.current, {
          theme: 'outline',
          size: 'large',
          shape: 'rectangular',
          text: mode === 'signup' ? 'signup_with' : 'signin_with',
          width,
        })
      })
      .catch((error) => {
        if (active) errorHandler.current?.(error.message)
      })

    return () => {
      active = false
      buttonContainer.current?.replaceChildren()
    }
  }, [mode])

  if (!GOOGLE_CLIENT_ID) {
    return (
      <div>
        <button
          className="flex w-full cursor-not-allowed items-center justify-center gap-3 rounded-xl border border-[#ded6c8] bg-white px-5 py-3 font-semibold text-stone-600 opacity-80"
          disabled
          type="button"
        >
          <GoogleMark />
          {buttonText}
        </button>
        <p className="mt-2 text-center text-xs text-stone-500">
          Google sign-in will be available after the site owner configures its Google client ID.
        </p>
      </div>
    )
  }

  return <div aria-label={buttonText} className="flex min-h-10 justify-center" ref={buttonContainer} />
}
