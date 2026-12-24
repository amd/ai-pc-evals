// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

/** One scheduled job: a name, when it runs (a cron expression) and the command it runs. */
export interface Job {
  name: string;
  cron: string;
  command: string;
}

const NAME = /^[a-z][a-z0-9-]*$/;

/** The jobs the scheduler knows, by name. */
export class JobTable {
  #jobs = new Map<string, Job>();

  /** Adds a job. Names are lower-case letters, digits and dashes, starting with a letter, and unique. */
  add(job: Job): void {
    if (!NAME.test(job.name)) {
      throw new Error(`bad job name "${job.name}"`);
    }
    if (this.#jobs.has(job.name)) {
      throw new Error(`there is already a job named "${job.name}"`);
    }
    if (job.command.trim() === "") {
      throw new Error(`job "${job.name}" has no command`);
    }
    this.#jobs.set(job.name, { ...job });
  }

  /** Removes a job; returns whether there was one. */
  remove(name: string): boolean {
    return this.#jobs.delete(name);
  }

  get(name: string): Job | undefined {
    const job = this.#jobs.get(name);
    return job && { ...job };
  }

  /** Every job, sorted by name. */
  list(): Job[] {
    return [...this.#jobs.values()].sort((a, b) => (a.name < b.name ? -1 : 1)).map((job) => ({ ...job }));
  }
}

/** Reads a jobs file: one job per line, `name | cron | command`. Blank lines and lines starting with # are skipped. */
export function readJobs(text: string): JobTable {
  const table = new JobTable();
  text.split(/\r?\n/).forEach((line, i) => {
    const trimmed = line.trim();
    if (trimmed === "" || trimmed.startsWith("#")) {
      return;
    }
    const parts = trimmed.split("|").map((part) => part.trim());
    if (parts.length !== 3) {
      throw new Error(`line ${i + 1}: expected "name | cron | command"`);
    }
    const [name, cron, command] = parts;
    table.add({ name, cron, command });
  });
  return table;
}
