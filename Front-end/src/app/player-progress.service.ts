import { Injectable, computed, signal } from '@angular/core';

@Injectable({ providedIn: 'root' })
export class PlayerProgressService {
  private readonly savedXp = Number(localStorage.getItem('spacegames_xp') || 740);
  private readonly experience = signal(Number.isFinite(this.savedXp) ? Math.max(0, this.savedXp) : 740);
  private readonly completed = signal(localStorage.getItem('spacegames_mission') === 'complete');
  readonly xp = this.experience.asReadonly();
  readonly missionComplete = this.completed.asReadonly();
  readonly level = computed(() => Math.floor(this.xp() / 1000) + 1);
  readonly levelProgress = computed(() => this.xp() % 1000 / 10);

  completeMission(): void {
    if (this.missionComplete()) return;
    this.completed.set(true);
    this.experience.update(value => value + 120);
    localStorage.setItem('spacegames_mission', 'complete');
    localStorage.setItem('spacegames_xp', String(this.xp()));
  }
}
