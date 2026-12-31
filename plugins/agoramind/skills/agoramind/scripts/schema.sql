CREATE TABLE topic(
 id TEXT PRIMARY KEY NOT NULL, title TEXT UNIQUE NOT NULL, tags TEXT NOT NULL,
 source TEXT NOT NULL, first_seen TEXT NOT NULL, last_seen TEXT NOT NULL,
 state TEXT NOT NULL DEFAULT 'pending'
);
CREATE TABLE invitation(
 topic TEXT REFERENCES topic ON DELETE CASCADE, day TEXT NOT NULL,
 state TEXT NOT NULL DEFAULT 'invited', PRIMARY KEY(topic,day)
);
CREATE TABLE discussion(
 id TEXT PRIMARY KEY NOT NULL, topic TEXT REFERENCES topic ON DELETE CASCADE,
 started TEXT NOT NULL, ended TEXT, state TEXT NOT NULL DEFAULT 'active',
 question TEXT NOT NULL, summary TEXT, review TEXT
);
CREATE UNIQUE INDEX one_open ON discussion(topic) WHERE state!='reviewed';
CREATE TABLE evidence(
 id TEXT PRIMARY KEY NOT NULL, topic TEXT REFERENCES topic ON DELETE CASCADE,
 origin TEXT NOT NULL, url TEXT NOT NULL, author TEXT NOT NULL, published TEXT NOT NULL,
 checked TEXT NOT NULL, kind TEXT NOT NULL, finding TEXT NOT NULL, limits TEXT NOT NULL,
 reliability TEXT NOT NULL, known INTEGER NOT NULL DEFAULT 0, UNIQUE(topic,origin), UNIQUE(topic,url)
);
CREATE TABLE reconsider(
 topic TEXT REFERENCES topic ON DELETE CASCADE, evidence TEXT PRIMARY KEY REFERENCES evidence ON DELETE CASCADE,
 pending INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE claim(
 id TEXT PRIMARY KEY NOT NULL, session TEXT REFERENCES discussion ON DELETE CASCADE,
 speaker TEXT CHECK(speaker IN ('user','agent')), body TEXT NOT NULL, scope TEXT NOT NULL,
 kind TEXT CHECK(kind IN ('fact','hypothesis','value','prediction')),
 status TEXT CHECK(status IN ('unchecked','supported','disputed','revised','withdrawn')),
 version INTEGER NOT NULL, previous TEXT UNIQUE REFERENCES claim ON DELETE CASCADE,
 reason TEXT
);
CREATE TABLE citation(
 subject TEXT REFERENCES claim ON DELETE CASCADE, evidence TEXT REFERENCES evidence ON DELETE CASCADE,
 relation TEXT CHECK(relation IN ('supports','opposes','qualifies')), PRIMARY KEY(subject,evidence)
);
CREATE TABLE link(
 subject TEXT REFERENCES claim ON DELETE CASCADE, target TEXT REFERENCES claim ON DELETE CASCADE,
 relation TEXT CHECK(relation IN ('supports','opposes','qualifies','supersedes')),
 CHECK(subject!=target), PRIMARY KEY(subject,target,relation)
);
CREATE TABLE observation(
 id TEXT PRIMARY KEY NOT NULL, session TEXT REFERENCES discussion ON DELETE CASCADE,
 dimension TEXT NOT NULL, note TEXT NOT NULL, basis TEXT NOT NULL, observed TEXT NOT NULL
);
CREATE TABLE preference(
 name TEXT PRIMARY KEY NOT NULL, value TEXT NOT NULL
);
PRAGMA user_version=1;
