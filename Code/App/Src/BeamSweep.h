#ifndef CFW_BEAM_SWEEP_H
#define CFW_BEAM_SWEEP_H

#include <Vector.h>
#include <stdlib.h>

// Retail 00416717 and 0048A1C6 multiply by 0.002 before scaling.
inline SINGLE BeamSweepCoordinate (SINGLE radius, SINGLE origin)
{
	const int draw = rand() % 1000;
	static const double scale = 0.002;
	SINGLE result;
	__asm
	{
		fild draw
		fmul scale
		fmul radius
		fsub radius
		fadd origin
		fstp result
	}
	return result;
}

inline Vector RandomBeamSweep (SINGLE radius, const Vector & origin = Vector(0, 0, 0))
{
	// 004892B7 rounds Z and Y separately, then adds X before its first store.
	const SINGLE z = BeamSweepCoordinate(radius, 0);
	const SINGLE y = BeamSweepCoordinate(radius, 0);
	const SINGLE x = BeamSweepCoordinate(radius, origin.x);
	return Vector(x, origin.y + y, origin.z + z);
}

#endif
