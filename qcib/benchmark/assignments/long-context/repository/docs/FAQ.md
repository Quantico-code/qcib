# reportforge FAQ

**Does reportforge support JSON input?**
Not yet. YAML and inline dictionaries are supported.

**Can I sort by a key other than `date`?**
Not yet. Ordering is by `(date, event)`.

**Is there a row limit by default?**
Yes. See the documentation on delivery limits — the number has changed
between releases, so check the reference for the release you are running.

**Why is my old configuration file still working?**
Backwards compatibility is deliberate. Deprecated keys and values are
supported through an announced transition window; check the migration guide
for what is scheduled to be removed.

**Does the CLI have a quiet mode?**
There is no dedicated quiet flag. Log verbosity is controlled through the
logging flags described in the reference documentation.

**Is reportforge thread-safe?**
`build` is a pure function over its inputs and is safe to call concurrently.
`load_config` only reads files.
