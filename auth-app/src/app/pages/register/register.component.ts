import { Component, DestroyRef } from '@angular/core';
import { FormBuilder, ValidatorFn, Validators } from '@angular/forms';
import { Router } from '@angular/router';
import { finalize } from 'rxjs/operators';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { AuthService, RegisterPayload } from '../../core/auth.service';

@Component({
  selector: 'app-register',
  templateUrl: './register.component.html',
  styleUrls: ['./register.component.scss']
})
export class RegisterComponent {
  isSubmitting = false;
  errorMessage = '';
  successMessage = '';

  readonly registerForm = this.fb.group(
    {
      name: ['', [Validators.required, Validators.minLength(3)]],
      email: ['', [Validators.required, Validators.email]],
      password: ['', [Validators.required, Validators.minLength(6)]],
      confirmPassword: ['', [Validators.required]]
    },
    { validators: [this.passwordsMatchValidator('password', 'confirmPassword')] }
  );

  constructor(
    private fb: FormBuilder,
    private authService: AuthService,
    private router: Router,
    private destroyRef: DestroyRef
  ) {}

  get name() {
    return this.registerForm.get('name');
  }

  get email() {
    return this.registerForm.get('email');
  }

  get password() {
    return this.registerForm.get('password');
  }

  get confirmPassword() {
    return this.registerForm.get('confirmPassword');
  }

  onSubmit(): void {
    if (this.registerForm.invalid) {
      this.registerForm.markAllAsTouched();
      return;
    }

    this.isSubmitting = true;
    this.errorMessage = '';
    this.successMessage = '';

    const payload = this.registerForm.getRawValue() as RegisterPayload & { confirmPassword: string };

    this.authService
      .register({
        name: payload.name,
        email: payload.email,
        password: payload.password
      })
      .pipe(
        takeUntilDestroyed(this.destroyRef),
        finalize(() => (this.isSubmitting = false))
      )
      .subscribe({
        next: () => {
          this.successMessage = 'Account created successfully! Redirecting to sign in...';
          setTimeout(() => {
            this.router.navigate(['/login'], { queryParams: { registered: 'true' } });
          }, 900);
        },
        error: (err) => {
          this.errorMessage = err?.message ?? 'Unable to create your account.';
        }
      });
  }

  private passwordsMatchValidator(passwordKey: string, confirmKey: string): ValidatorFn {
    return (formGroup) => {
      const password = formGroup.get(passwordKey);
      const confirm = formGroup.get(confirmKey);

      if (!password || !confirm) {
        return null;
      }

      const mismatch = password.value !== confirm.value;
      if (mismatch) {
        confirm.setErrors({ ...(confirm.errors ?? {}), mismatch: true });
      } else {
        const currentErrors = { ...(confirm.errors ?? {}) };
        delete currentErrors['mismatch'];
        confirm.setErrors(Object.keys(currentErrors).length ? currentErrors : null);
      }

      return mismatch ? { mismatch: true } : null;
    };
  }
}
