import { Injectable } from '@angular/core';
import { BehaviorSubject, Observable, of, throwError } from 'rxjs';
import { delay, tap } from 'rxjs/operators';

export interface AuthUser {
  id: string;
  name: string;
  email: string;
}

export interface RegisterPayload {
  name: string;
  email: string;
  password: string;
}

export interface LoginPayload {
  email: string;
  password: string;
}

interface StoredUser extends AuthUser {
  password: string;
}

const USERS_KEY = 'demo-auth-users';
const SESSION_KEY = 'demo-auth-session';

@Injectable({
  providedIn: 'root'
})
export class AuthService {
  private memoryStorage = new Map<string, string>();
  private currentUserSubject = new BehaviorSubject<AuthUser | null>(null);

  readonly currentUser$ = this.currentUserSubject.asObservable();

  constructor() {
    const existingSession = this.readSession();
    if (existingSession) {
      this.currentUserSubject.next(existingSession);
    }
  }

  register(payload: RegisterPayload): Observable<AuthUser> {
    const users = this.readUsers();
    const emailExists = users.some(
      (user) => user.email.toLowerCase() === payload.email.toLowerCase()
    );

    if (emailExists) {
      return throwError(() => new Error('This e-mail is already registered.'));
    }

    const newUser: StoredUser = {
      id: this.generateUserId(),
      name: payload.name.trim(),
      email: payload.email.trim().toLowerCase(),
      password: payload.password
    };

    users.push(newUser);
    this.writeUsers(users);

    return of(this.stripPassword(newUser)).pipe(delay(500));
  }

  login(credentials: LoginPayload): Observable<AuthUser> {
    const users = this.readUsers();
    const found = users.find(
      (user) =>
        user.email.toLowerCase() === credentials.email.trim().toLowerCase() &&
        user.password === credentials.password
    );

    if (!found) {
      return throwError(() => new Error('Invalid email or password.'));
    }

    return of(this.stripPassword(found)).pipe(
      delay(400),
      tap((user) => {
        this.persistSession(user);
        this.currentUserSubject.next(user);
      })
    );
  }

  logout(): void {
    this.currentUserSubject.next(null);
    this.removeItem(SESSION_KEY);
  }

  isAuthenticated(): boolean {
    return Boolean(this.currentUserSubject.value);
  }

  private readUsers(): StoredUser[] {
    const raw = this.getItem(USERS_KEY);
    return raw ? (JSON.parse(raw) as StoredUser[]) : [];
  }

  private writeUsers(users: StoredUser[]): void {
    this.setItem(USERS_KEY, JSON.stringify(users));
  }

  private persistSession(user: AuthUser): void {
    this.setItem(SESSION_KEY, JSON.stringify(user));
  }

  private readSession(): AuthUser | null {
    const raw = this.getItem(SESSION_KEY);
    return raw ? (JSON.parse(raw) as AuthUser) : null;
  }

  private stripPassword(user: StoredUser): AuthUser {
    const { password, ...safeUser } = user;
    return safeUser;
  }

  private generateUserId(): string {
    return `user-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 7)}`;
  }

  private get storage(): Storage | null {
    try {
      return typeof localStorage !== 'undefined' ? localStorage : null;
    } catch {
      return null;
    }
  }

  private getItem(key: string): string | null {
    const store = this.storage;
    if (store) {
      return store.getItem(key);
    }

    return this.memoryStorage.get(key) ?? null;
  }

  private setItem(key: string, value: string): void {
    const store = this.storage;
    if (store) {
      store.setItem(key, value);
      return;
    }

    this.memoryStorage.set(key, value);
  }

  private removeItem(key: string): void {
    const store = this.storage;
    if (store) {
      store.removeItem(key);
      return;
    }

    this.memoryStorage.delete(key);
  }
}
