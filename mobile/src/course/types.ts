// Shapes of the JSON written by course/tools/app_export.py.

export type Line = { speaker?: string; de: string; uz: string };
export type Gloss = { de: string; uz: string };
export type FormField = { label: string; value: string; given?: boolean };

export type Text = {
  id: string;
  section: 'texts' | 'extra';
  type: 'dialog' | 'reading';
  title_de: string;
  title_uz: string;
  situation_uz: string;
  lines: Line[];
  body: Line[];
  form?: { title: string; fields: FormField[] };
  glossary: Gloss[];
  audio?: string;
};

export type Grammar = {
  title_uz: string;
  explanation_uz: string;
  table: { header?: string[]; rows?: string[][] } & Record<string, unknown>;
};

type Base = { id: string; number: number; instruction_uz: string; text?: string; section: 'texts' | 'telc' | 'extra'; audio?: string };

export type Exercise = Base &
  (
    | { type: 'true_false'; items: { de: string; answer: boolean }[] }
    | { type: 'choice'; items: { de: string; options: string[]; answer: string }[] }
    | { type: 'gap'; items: { de: string; answer: string }[] }
    | { type: 'order'; items: { words: string[]; answer: string }[] }
    | { type: 'match'; pairs: { left: string; right: string }[] }
    | { type: 'sort'; groups: Record<string, string[]> }
    | { type: 'speak' | 'write'; cues?: string[]; model_de?: string; model_uz?: string }
    | { type: 'form'; source_de?: string; glossary?: Gloss[]; fields: FormField[] }
  );

export type Word = { id: string; de: string; uz: string; ex_de: string; ex_uz: string; core: boolean };

export type Unit = {
  unit: number;
  level: 'A1' | 'A2';
  title_de: string;
  title_uz: string;
  grammar_uz: string;
  can_do_uz: string[];
  telc: string;
  intro_uz: string;
  texts: Text[];
  grammar: Grammar[];
  exercises: Exercise[];
  words: Word[];
};

export type UnitSummary = { unit: number; level: 'A1' | 'A2'; title_de: string; title_uz: string; words: number; texts: number };
