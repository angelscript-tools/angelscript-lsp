import * as path from 'path';

/** @brief Lists supported runner executable names in priority order within a PATH directory. */
export const RUNNER_NAMES = ['angelscript', 'asc', 'angelscript-cli'] as const;

/** @brief Supplies the host environment and executable file check for runner discovery. */
export interface RunnerResolverDependencies {
    /** @brief Environment variables to search for PATH and, on Windows, PATHEXT. */
    readonly env: Readonly<NodeJS.ProcessEnv>;
    /** @brief Platform whose path syntax and executable extensions apply. */
    readonly platform: NodeJS.Platform;
    /** @brief Checks whether a candidate is an executable file. */
    readonly fileExists: (candidate: string) => boolean;
}

/**
 * @brief Finds the external AngelScript runner from an explicit setting or PATH.
 * Searches PATH directories in order, then runner names in priority order, then Windows PATHEXT entries in order.
 * @param[in] setting Absolute runner path, or an empty string to search PATH.
 * @param[in] deps Host discovery inputs, including the candidate file check.
 * @return The first matching path, or a not-found error if discovery fails.
 */
export function resolveRunner(
    setting: string,
    { env, platform, fileExists }: RunnerResolverDependencies
): { path: string } | { error: 'not-found' } {
    const windows = platform === 'win32';
    const platformPath = windows ? path.win32 : path.posix;
    if (setting) {
        return platformPath.isAbsolute(setting) && fileExists(setting)
            ? { path: setting }
            : { error: 'not-found' };
    }

    const readEnv = (name: string): string | undefined => {
        const key = windows ? Object.keys(env).find(key => key.toUpperCase() === name) : name;
        return key === undefined ? undefined : env[key];
    };
    const extensions = windows
        ? (readEnv('PATHEXT') || '.EXE').split(platformPath.delimiter)
            .map(extension => extension.trim().toLowerCase())
            .filter(Boolean)
        : [''];
    for (const entry of (readEnv('PATH') ?? '').split(platformPath.delimiter)) {
        const directory = windows ? entry.replace(/^"(.*)"$/, '$1') : entry;
        if (!directory) {
            continue;
        }
        for (const name of RUNNER_NAMES) {
            for (const extension of extensions) {
                const candidate = platformPath.join(directory, `${name}${extension}`);
                if (fileExists(candidate)) {
                    return { path: candidate };
                }
            }
        }
    }
    return { error: 'not-found' };
}

/** @brief Describes the editor document F5 would run when no launch configuration exists. */
export interface ActiveScript {
    /** @brief Language identifier of the document. */
    readonly languageId: string;
    /** @brief URI scheme of the document, such as `file` or `untitled`. */
    readonly scheme: string;
    /** @brief File system path of the document when it is a saved file. */
    readonly fsPath: string;
}

/**
 * @brief Decides whether F5 without a launch configuration runs the open script or attaches to an engine.
 * @param[in] script The active editor document, or undefined when no editor is active.
 * @param[in] runner The result of runner discovery for the document's folder.
 * @return The file to run when the document is a saved AngelScript file and a runner exists, or undefined to attach.
 */
export function scriptToRun(
    script: ActiveScript | undefined,
    runner: ReturnType<typeof resolveRunner>
): string | undefined {
    if (script === undefined || script.languageId !== 'angelscript' || script.scheme !== 'file' || 'error' in runner) {
        return undefined;
    }
    return script.fsPath;
}
